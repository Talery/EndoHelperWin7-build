from __future__ import annotations

import json
import logging
import ntpath
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from endohelper.config.atomic_io import atomic_write_json

LOGGER = logging.getLogger(__name__)

APP_PRODUCT = "EndoHelperWin7"
UPDATE_MANIFEST_NAME = "manifest.json"
UPDATE_ENV_DIR = "ENDOHELPER_UPDATE_DIR"
UPDATER_EXE_NAME = "EndoHelperUpdater.exe"
MAIN_EXE_NAME = "EndoHelper.exe"
CURRENT_VERSION_ENV = "ENDOHELPER_CURRENT_VERSION"
PACKAGE_TYPE_FULL = "full"
PACKAGE_TYPE_DELTA = "delta"
EMBEDDED_BUNDLE_ENV = "ENDOHELPER_EMBEDDED_BUNDLE_PATH"
EMBEDDED_BUNDLE_NAME = "EndoHelper-embedded-update.zip"
EXCLUDED_BUNDLE_NAMES = {
    "endohelper.log",
    "endohelper-updater.log",
    "manifest.json",
    "endohelperupdater.exe",
    "profile_state.json",
    ".endohelper-update.lock",
}
EXCLUDED_BUNDLE_DIRS = {
    "__pycache__",
    "doc",
    "output",
    "profiles",
    "settings",
    "updates",
}
MAX_MANIFEST_BYTES = 2 * 1024 * 1024
MAX_EXPANDED_BYTES = 512 * 1024 * 1024
WINDOWS_DEVICES = {"con", "prn", "aux", "nul"} | {
    f"{prefix}{number}" for prefix in ("com", "lpt") for number in range(1, 10)
}
VERSION_RE = re.compile(r'__version__\s*=\s*"([^"]+)"')
UPDATE_BUNDLE_NAME_RE = re.compile(r"^EndoHelper-.*-update\.zip$", re.IGNORECASE)
UPDATE_DISABLED_X86_MESSAGE = (
    "Обновления для 32-битной (x86) сборки временно отключены. "
    "Скачайте полный ZIP x86 и распакуйте его в новую отдельную папку."
)


@dataclass(frozen=True)
class UpdateFileEntry:
    path: str
    sha256: str
    size: int

    def to_payload(self) -> Dict[str, Any]:
        return {
            "path": self.path,
            "sha256": self.sha256,
            "size": int(self.size),
        }

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> "UpdateFileEntry":
        return cls(
            path=normalize_manifest_path(payload.get("path", "")),
            sha256=str(payload.get("sha256", "")).strip().lower(),
            size=int(payload.get("size", 0) or 0),
        )


@dataclass(frozen=True)
class UpdateManifest:
    product: str
    package_type: str
    target_version: str
    build_id: str
    launch_executable: str
    files: Tuple[UpdateFileEntry, ...]
    changelog: str = ""
    base_version: Optional[str] = None
    remove_paths: Tuple[str, ...] = ()
    base_files: Tuple[UpdateFileEntry, ...] = ()

    def to_payload(self) -> Dict[str, Any]:
        payload = {
            "product": self.product,
            "package_type": self.package_type,
            "target_version": self.target_version,
            "build_id": self.build_id,
            "launch_executable": self.launch_executable,
            "changelog": self.changelog,
            "files": [item.to_payload() for item in self.files],
            "remove_paths": list(self.remove_paths),
        }
        if self.base_version:
            payload["base_version"] = self.base_version
        if self.base_files:
            payload["base_files"] = [item.to_payload() for item in self.base_files]
        return payload

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> "UpdateManifest":
        files = tuple(UpdateFileEntry.from_payload(item) for item in payload.get("files", []) or [])
        remove_paths = tuple(normalize_manifest_path(item) for item in payload.get("remove_paths", []) or [])
        return cls(
            product=str(payload.get("product", "")).strip(),
            package_type=str(payload.get("package_type", "")).strip().lower(),
            target_version=str(payload.get("target_version", "")).strip(),
            build_id=str(payload.get("build_id", "")).strip(),
            launch_executable=str(payload.get("launch_executable", "")).strip() or MAIN_EXE_NAME,
            changelog=normalize_changelog_text(payload.get("changelog", "")),
            files=files,
            base_version=str(payload.get("base_version", "")).strip() or None,
            remove_paths=remove_paths,
            base_files=tuple(UpdateFileEntry.from_payload(item) for item in payload.get("base_files", []) or []),
        )


@dataclass(frozen=True)
class UpdateWorkspace:
    root: str
    pending_dir: str
    working_dir: str
    applied_dir: str
    failed_dir: str


@dataclass(frozen=True)
class UpdateApplyResult:
    manifest: UpdateManifest
    bundle_archive_path: str
    applied_files: Tuple[str, ...]
    removed_files: Tuple[str, ...]


@dataclass(frozen=True)
class ResolvedUpdateSource:
    kind: str
    bundle_path: str
    preserve_source: bool = False


def is_frozen_x86() -> bool:
    """Возвращает True для замороженной 32-битной (x86) сборки."""
    return bool(getattr(sys, "frozen", False)) and sys.maxsize <= 0x7FFFFFFF


def normalize_manifest_path(value: Any) -> str:
    normalized = str(value or "").replace("\\", "/")
    if not normalized:
        raise ValueError("Manifest path is required")
    parts = normalized.split("/")
    if ntpath.isabs(normalized) or any(
        not part
        or part != part.strip()
        or part.endswith(".")
        or re.search(r'[<>:"|?*\x00-\x1f]', part)
        or part.split(".", 1)[0].casefold() in WINDOWS_DEVICES
        for part in parts
    ):
        raise ValueError("Manifest path must stay inside the app directory")
    return "/".join(parts)


def _inside_install(root: str, path: str) -> str:
    target = os.path.join(root, normalize_manifest_path(path).replace("/", os.sep))
    if os.path.normcase(os.path.realpath(target)) != os.path.normcase(target):
        raise ValueError("Пакет не может изменять файлы через ссылку или перенаправленную папку.")
    return target


def normalize_changelog_text(value: Any) -> str:
    text = str(value or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return ""
    return "\n".join(line.rstrip() for line in text.split("\n")).strip()


def read_source_tree_version(project_root: Optional[str] = None) -> str:
    if project_root:
        init_path = Path(project_root).resolve() / "endohelper" / "__init__.py"
    else:
        init_path = Path(__file__).resolve().parents[2] / "__init__.py"
    text = init_path.read_text(encoding="utf-8")
    match = VERSION_RE.search(text)
    if not match:
        raise ValueError("Could not resolve __version__ from endohelper/__init__.py")
    return match.group(1).strip()


def get_running_app_version(default: str = "0.0.0") -> str:
    try:
        from endohelper import __version__

        return str(__version__).strip() or default
    except Exception:
        return default


def compute_file_sha256(path: str) -> str:
    digest = sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def ensure_update_workspace(root_dir: Optional[str] = None, env: Optional[Mapping[str, str]] = None) -> UpdateWorkspace:
    env_map = env or os.environ
    if root_dir:
        root = os.path.abspath(root_dir)
    else:
        configured = str(env_map.get(UPDATE_ENV_DIR, "")).strip()
        if configured:
            root = os.path.abspath(configured)
        else:
            local_appdata = str(env_map.get("LOCALAPPDATA", "")).strip()
            if local_appdata:
                root = os.path.join(os.path.abspath(local_appdata), "EndoHelper", "updates")
            else:
                root = os.path.join(tempfile.gettempdir(), "EndoHelper", "updates")

    pending_dir = os.path.join(root, "pending")
    working_dir = os.path.join(root, "working")
    applied_dir = os.path.join(root, "applied")
    failed_dir = os.path.join(root, "failed")
    for directory in (pending_dir, working_dir, applied_dir, failed_dir):
        os.makedirs(directory, exist_ok=True)
    return UpdateWorkspace(
        root=root,
        pending_dir=pending_dir,
        working_dir=working_dir,
        applied_dir=applied_dir,
        failed_dir=failed_dir,
    )


def is_protected_install_path(path: str, env: Optional[Mapping[str, str]] = None) -> bool:
    cleaned = str(path or "").strip()
    if not cleaned:
        return True
    target = os.path.normcase(os.path.realpath(cleaned))

    env_map = env or os.environ
    roots: List[str] = []
    for key in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "SystemRoot", "WINDIR"):
        value = str(env_map.get(key, "")).strip()
        if value:
            roots.append(os.path.normcase(os.path.realpath(value)))
    for root in list(roots):
        roots.append(os.path.join(root, "System32"))
        roots.append(os.path.join(root, "SysWOW64"))

    seen = set()
    for root in roots:
        normalized_root = os.path.normcase(os.path.abspath(root))
        if normalized_root in seen:
            continue
        seen.add(normalized_root)
        if target == normalized_root or target.startswith(normalized_root + os.sep):
            return True
    return False


def load_update_manifest(path: str) -> UpdateManifest:
    with open(path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    manifest = UpdateManifest.from_payload(payload)
    validate_update_manifest(manifest)
    return manifest


def load_bundle_manifest(bundle_path: str) -> UpdateManifest:
    with zipfile.ZipFile(bundle_path, "r") as archive:
        with archive.open(UPDATE_MANIFEST_NAME, "r") as handle:
            raw = handle.read(MAX_MANIFEST_BYTES + 1)
            if len(raw) > MAX_MANIFEST_BYTES:
                raise ValueError("Update manifest exceeds the size limit")
            payload = json.loads(raw.decode("utf-8"))
    manifest = UpdateManifest.from_payload(payload)
    validate_update_manifest(manifest)
    return manifest


def validate_update_manifest(manifest: UpdateManifest) -> None:
    if manifest.product != APP_PRODUCT:
        raise ValueError("Unsupported update package product")
    if manifest.package_type not in (PACKAGE_TYPE_FULL, PACKAGE_TYPE_DELTA):
        raise ValueError("Unsupported update package type")
    if not manifest.target_version:
        raise ValueError("Update target version is required")
    if not manifest.build_id:
        raise ValueError("Update build id is required")
    if manifest.launch_executable.casefold() != MAIN_EXE_NAME.casefold():
        raise ValueError("Unexpected launch executable")
    if manifest.package_type == PACKAGE_TYPE_DELTA and not manifest.base_version:
        raise ValueError("Delta package requires base_version")
    seen = _validate_file_entries(manifest.files)
    if manifest.base_files:
        if manifest.package_type != PACKAGE_TYPE_DELTA:
            raise ValueError("Base file entries require a delta update")
        _validate_file_entries(manifest.base_files)
    if sum(entry.size for entry in manifest.files) > MAX_EXPANDED_BYTES:
        raise ValueError("Update payload exceeds the size limit")
    for rel_path in manifest.remove_paths:
        path = normalize_manifest_path(rel_path)
        if path.casefold() in seen or should_exclude_bundle_path(path) or path.casefold() == MAIN_EXE_NAME.casefold():
            raise ValueError("Update contains an invalid removal")
        seen.add(path.casefold())


def _validate_file_entries(entries: Sequence[UpdateFileEntry]) -> set[str]:
    seen: set[str] = set()
    for entry in entries:
        path = normalize_manifest_path(entry.path)
        if path != entry.path or should_exclude_bundle_path(path):
            raise ValueError("Update includes a path outside the program payload")
        if not re.fullmatch(r"[0-9a-f]{64}", entry.sha256) or entry.size < 0:
            raise ValueError("Invalid file metadata in update manifest")
        key = path.casefold()
        if key in seen:
            raise ValueError("Duplicate file path in update manifest")
        seen.add(key)
    return seen


def find_pending_update_bundle(workspace: UpdateWorkspace) -> Optional[str]:
    entries: List[Tuple[float, str]] = []
    for name in os.listdir(workspace.pending_dir):
        if not name.lower().endswith(".zip"):
            continue
        path = os.path.join(workspace.pending_dir, name)
        if os.path.isfile(path):
            entries.append((os.path.getmtime(path), path))
    if not entries:
        return None
    entries.sort(reverse=True)
    return entries[0][1]


def find_app_root_update_bundle(app_dir: str) -> Optional[str]:
    app_root = os.path.abspath(app_dir)
    entries: List[Tuple[float, str]] = []
    for name in os.listdir(app_root):
        if not UPDATE_BUNDLE_NAME_RE.match(name):
            continue
        path = os.path.join(app_root, name)
        if os.path.isfile(path):
            entries.append((os.path.getmtime(path), path))
    if not entries:
        return None
    entries.sort(reverse=True)
    return entries[0][1]


def resolve_runtime_resource_dir() -> str:
    if getattr(sys, "frozen", False):
        runtime_dir = getattr(sys, "_MEIPASS", "")
        if runtime_dir:
            return os.path.abspath(str(runtime_dir))
    return os.path.abspath(os.getcwd())


def resolve_embedded_bundle_path(env: Optional[Mapping[str, str]] = None) -> Optional[str]:
    env_map = env or os.environ
    configured = str(env_map.get(EMBEDDED_BUNDLE_ENV, "")).strip()
    candidates: List[str] = []
    if configured:
        candidates.append(configured)
    runtime_dir = resolve_runtime_resource_dir()
    candidates.append(os.path.join(runtime_dir, EMBEDDED_BUNDLE_NAME))
    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            resolved = os.path.abspath(candidate)
            LOGGER.debug("Resolved embedded update bundle path=%s", resolved)
            return resolved
    LOGGER.debug("Embedded update bundle not found candidates=%s", candidates)
    return None


def is_endohelper_app_dir(path: str) -> bool:
    target = os.path.abspath(str(path or "").strip())
    if not target or not os.path.isdir(target):
        return False
    launch_targets = (
        os.path.join(target, MAIN_EXE_NAME),
        os.path.join(target, "gui.py"),
    )
    return any(os.path.isfile(candidate) for candidate in launch_targets)


def resolve_installation_dir(
    explicit_app_dir: Optional[str] = None,
    *,
    current_process_dir: Optional[str] = None,
    working_dir: Optional[str] = None,
) -> Optional[str]:
    candidates: List[str] = []
    seen = set()
    for raw_path in (
        explicit_app_dir,
        current_process_dir,
        working_dir,
        os.path.dirname(str(current_process_dir or "").strip()) if current_process_dir else "",
    ):
        candidate = os.path.abspath(str(raw_path or "").strip()) if str(raw_path or "").strip() else ""
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        LOGGER.debug("Checking app dir candidate=%s", candidate)
        if is_endohelper_app_dir(candidate):
            LOGGER.info("Resolved installed app dir=%s", candidate)
            return candidate
    LOGGER.debug("Failed to resolve installed app dir from automatic candidates")
    return None


def resolve_update_source(
    *,
    explicit_bundle_path: str = "",
    app_dir: str = "",
    workspace: Optional[UpdateWorkspace] = None,
    env: Optional[Mapping[str, str]] = None,
    allow_embedded: bool = True,
) -> Optional[ResolvedUpdateSource]:
    bundle_path = str(explicit_bundle_path or "").strip()
    if bundle_path:
        resolved = os.path.abspath(bundle_path)
        LOGGER.info("Resolved update source kind=explicit path=%s", resolved)
        return ResolvedUpdateSource(kind="explicit", bundle_path=resolved, preserve_source=False)

    if allow_embedded:
        embedded_path = resolve_embedded_bundle_path(env=env)
        if embedded_path:
            LOGGER.info("Resolved update source kind=embedded path=%s", embedded_path)
            return ResolvedUpdateSource(kind="embedded", bundle_path=embedded_path, preserve_source=True)

    if app_dir:
        app_root_bundle = find_app_root_update_bundle(app_dir)
        if app_root_bundle:
            LOGGER.info("Resolved update source kind=app-root path=%s", app_root_bundle)
            return ResolvedUpdateSource(kind="app-root", bundle_path=app_root_bundle, preserve_source=False)

    effective_workspace = workspace or ensure_update_workspace(env=env)
    pending_bundle = find_pending_update_bundle(effective_workspace)
    if pending_bundle:
        LOGGER.info("Resolved update source kind=pending path=%s", pending_bundle)
        return ResolvedUpdateSource(kind="pending", bundle_path=pending_bundle, preserve_source=False)
    LOGGER.debug("No update source resolved app_dir=%s", os.path.abspath(app_dir) if app_dir else "")
    return None


def build_current_release_manifest(
    source_dir: str,
    *,
    target_version: str,
    build_id: str,
    changelog: str = "",
    base_version: Optional[str] = None,
    base_dir: Optional[str] = None,
    launch_executable: str = MAIN_EXE_NAME,
) -> UpdateManifest:
    source_root = os.path.abspath(source_dir)
    current_files = collect_bundle_file_entries(source_root)
    package_type = PACKAGE_TYPE_FULL
    remove_paths: Tuple[str, ...] = ()
    base_entries: Tuple[UpdateFileEntry, ...] = ()

    if base_dir:
        package_type = PACKAGE_TYPE_DELTA
        base_root = os.path.abspath(base_dir)
        base_files = collect_bundle_file_entries(base_root)
        base_entries = tuple(base_files[path] for path in sorted(base_files))
        changed_paths = []
        for rel_path, entry in current_files.items():
            base_entry = base_files.get(rel_path)
            if base_entry is None or base_entry.sha256 != entry.sha256 or base_entry.size != entry.size:
                changed_paths.append(rel_path)
        changed_paths.sort()
        removed_paths = sorted(set(base_files) - set(current_files))
        current_files = {path: current_files[path] for path in changed_paths}
        remove_paths = tuple(removed_paths)
        if not base_version:
            base_manifest_path = os.path.join(base_root, UPDATE_MANIFEST_NAME)
            if os.path.exists(base_manifest_path):
                base_version = load_update_manifest(base_manifest_path).target_version
        if not base_version:
            raise ValueError("Delta update requires base_version or base manifest")
        if not current_files and not remove_paths:
            raise ValueError("No changes detected for delta update bundle")

    manifest = UpdateManifest(
        product=APP_PRODUCT,
        package_type=package_type,
        target_version=str(target_version).strip(),
        build_id=str(build_id).strip(),
        changelog=normalize_changelog_text(changelog),
        base_version=str(base_version).strip() or None,
        launch_executable=str(launch_executable).strip() or MAIN_EXE_NAME,
        files=tuple(current_files[path] for path in sorted(current_files)),
        remove_paths=remove_paths,
        base_files=base_entries,
    )
    validate_update_manifest(manifest)
    return manifest


def collect_bundle_file_entries(source_dir: str) -> Dict[str, UpdateFileEntry]:
    result: Dict[str, UpdateFileEntry] = {}
    root = os.path.abspath(source_dir)
    for current_root, dir_names, file_names in os.walk(root):
        dir_names[:] = [name for name in dir_names if name.lower() not in EXCLUDED_BUNDLE_DIRS]
        file_names.sort()
        for file_name in file_names:
            full_path = os.path.join(current_root, file_name)
            rel_path = os.path.relpath(full_path, root).replace("\\", "/")
            if should_exclude_bundle_path(rel_path):
                continue
            result[rel_path] = UpdateFileEntry(
                path=rel_path,
                sha256=compute_file_sha256(full_path),
                size=os.path.getsize(full_path),
            )
    return result


def should_exclude_bundle_path(rel_path: str) -> bool:
    normalized = normalize_manifest_path(rel_path)
    parts = normalized.split("/")
    if any(part.lower() in EXCLUDED_BUNDLE_DIRS or part.lower().startswith("protocol_texts") for part in parts[:-1]):
        return True
    filename = parts[-1].lower()
    return (
        filename in EXCLUDED_BUNDLE_NAMES
        or filename.endswith((".xls", ".xlsx", ".xlsm", ".ods", ".doc", ".docx", ".docm", ".dotx", ".dotm", ".odt", ".log"))
        or UPDATE_BUNDLE_NAME_RE.fullmatch(filename) is not None
        or (filename.endswith(".json") and filename.startswith(("settings", "replacements")))
    )


def write_release_manifest(source_dir: str, manifest: UpdateManifest) -> str:
    manifest_path = os.path.join(os.path.abspath(source_dir), UPDATE_MANIFEST_NAME)
    atomic_write_json(manifest_path, manifest.to_payload(), ensure_ascii=False, indent=2)
    return manifest_path


def build_update_bundle(
    source_dir: str,
    output_dir: str,
    *,
    target_version: Optional[str] = None,
    changelog: str = "",
    base_dir: Optional[str] = None,
    base_version: Optional[str] = None,
    build_id: Optional[str] = None,
    launch_executable: str = MAIN_EXE_NAME,
) -> Tuple[str, UpdateManifest]:
    source_root = os.path.abspath(source_dir)
    output_root = os.path.abspath(output_dir)
    os.makedirs(output_root, exist_ok=True)

    version = str(target_version or read_source_tree_version()).strip()
    bundle_build_id = str(build_id or datetime.utcnow().strftime("%Y%m%d%H%M%S")).strip()
    manifest = build_current_release_manifest(
        source_root,
        target_version=version,
        build_id=bundle_build_id,
        changelog=changelog,
        base_version=base_version,
        base_dir=base_dir,
        launch_executable=launch_executable,
    )

    bundle_kind = "delta" if manifest.package_type == PACKAGE_TYPE_DELTA else "full"
    bundle_name = f"EndoHelper-{manifest.target_version}-{bundle_kind}-update.zip"
    bundle_path = os.path.join(output_root, bundle_name)

    with zipfile.ZipFile(bundle_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            UPDATE_MANIFEST_NAME,
            json.dumps(manifest.to_payload(), ensure_ascii=False, indent=2, sort_keys=True),
        )
        for entry in manifest.files:
            archive.write(
                os.path.join(source_root, entry.path.replace("/", os.sep)),
                arcname=f"payload/{entry.path}",
            )
    return bundle_path, manifest


def start_pending_update(
    app_dir: Optional[str] = None,
    *,
    env: Optional[Mapping[str, str]] = None,
    popen_factory=subprocess.Popen,
) -> bool:
    if is_frozen_x86():
        LOGGER.info("Skipped pending update launch for frozen x86 build")
        return False
    target_app_dir = os.path.abspath(app_dir or resolve_current_app_dir())
    workspace = ensure_update_workspace(env=env)
    bundle_path = find_app_root_update_bundle(target_app_dir) or find_pending_update_bundle(workspace)
    if not bundle_path:
        return False

    if is_protected_install_path(target_app_dir, env=env):
        quarantine_bundle(bundle_path, workspace.failed_dir, suffix="protected-path")
        show_update_message(
            "EndoHelper update",
            "Автообновление заблокировано: программа установлена в защищённый каталог. "
            "Для Win7 SP1 используйте папку вне Program Files.",
        )
        return False

    try:
        manifest = load_bundle_manifest(bundle_path)
    except Exception as exc:
        quarantine_bundle(bundle_path, workspace.failed_dir, suffix="invalid")
        show_update_message("EndoHelper update", f"Пакет обновления повреждён: {exc}")
        return False

    current_version = resolve_installed_version(target_app_dir)
    if manifest.target_version == current_version:
        quarantine_bundle(bundle_path, workspace.failed_dir, suffix="same-version")
        LOGGER.warning("Rejected update bundle with the current version already installed: %s", bundle_path)
        return False

    # Even the 2.1.1 installer leaves a declined ZIP where it found it.
    # Hand it a path outside both startup queues, so cancel cannot trap the user.
    deferred_dir = os.path.join(workspace.root, "deferred")
    os.makedirs(deferred_dir, exist_ok=True)
    deferred_path = os.path.join(deferred_dir, os.path.basename(bundle_path))
    if os.path.exists(deferred_path):
        deferred_path = os.path.join(tempfile.mkdtemp(dir=deferred_dir), os.path.basename(bundle_path))
    command = build_updater_command(
        bundle_path=deferred_path,
        app_dir=target_app_dir,
        current_version=current_version,
    )
    if not command:
        quarantine_bundle(bundle_path, workspace.failed_dir, suffix="missing-updater")
        show_update_message("EndoHelper update", "Не найден EndoHelperUpdater. Обновление не запущено.")
        return False

    shutil.move(bundle_path, deferred_path)
    try:
        if getattr(sys, "frozen", False):
            popen_factory(command, cwd=target_app_dir, close_fds=True, env=updater_child_environment())
        else:
            popen_factory(command, cwd=target_app_dir, close_fds=True)
    except OSError:
        show_update_message("EndoHelper update", f"Установщик недоступен. Пакет сохранён в {deferred_path}")
        return False
    return True


def build_updater_command(bundle_path: str, app_dir: str, current_version: str) -> List[str]:
    restart_cmd = default_restart_command(app_dir)
    restart_payload = json.dumps(restart_cmd, ensure_ascii=False)
    updater_exe = os.path.join(app_dir, UPDATER_EXE_NAME)
    if getattr(sys, "frozen", False):
        if not os.path.isfile(updater_exe):
            return []
        return [
            updater_exe,
            "--apply",
            os.path.abspath(bundle_path),
            "--app-dir",
            os.path.abspath(app_dir),
            "--current-version",
            str(current_version).strip(),
            "--restart-cmd-json",
            restart_payload,
        ]

    return [
        sys.executable,
        "-m",
        "endohelper.updater_cli",
        "--apply",
        os.path.abspath(bundle_path),
        "--app-dir",
        os.path.abspath(app_dir),
        "--current-version",
        str(current_version).strip(),
        "--restart-cmd-json",
        restart_payload,
    ]


def apply_update_bundle(
    bundle_path: str,
    app_dir: str,
    *,
    current_version: Optional[str] = None,
    workspace: Optional[UpdateWorkspace] = None,
    expected_sha256: Optional[str] = None,
) -> UpdateApplyResult:
    target_app_dir = os.path.realpath(app_dir)
    if is_protected_install_path(target_app_dir):
        raise PermissionError("Auto-update is blocked for protected install paths")

    update_workspace = workspace or ensure_update_workspace()
    with _install_lock(target_app_dir):
        return _apply_bundle_transaction(
            bundle_path, target_app_dir, current_version, update_workspace, expected_sha256,
        )


@contextmanager
def _install_lock(app_dir: str):
    path = _inside_install(app_dir, ".endohelper-update.lock")
    with open(path, "a+b") as handle:
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("Для этой установки уже запущено обновление.") from exc
        yield


def _apply_bundle_transaction(
    bundle_path: str,
    target_app_dir: str,
    current_version: Optional[str],
    workspace: UpdateWorkspace,
    expected_sha256: Optional[str],
) -> UpdateApplyResult:
    session_root = tempfile.mkdtemp(prefix="apply-", dir=workspace.working_dir)
    stage_root = os.path.join(session_root, "payload")
    backup_root = os.path.join(session_root, "backup")
    working_bundle_path = os.path.join(session_root, os.path.basename(bundle_path))
    removed_files: List[str] = []
    applied_files: List[str] = []
    keep_session = False
    try:
        shutil.move(bundle_path, working_bundle_path)
        if expected_sha256 is not None and compute_file_sha256(working_bundle_path) != expected_sha256:
            raise ValueError("Контрольная сумма загруженного патча не совпадает.")
        manifest = load_bundle_manifest(working_bundle_path)
        active_version = str(current_version or resolve_installed_version(target_app_dir)).strip()
        validate_manifest_for_install(manifest, active_version)
        if expected_sha256 is not None and (manifest.package_type != PACKAGE_TYPE_DELTA or not manifest.base_files):
            raise ValueError("Загруженный пакет не содержит проверяемого инкрементального обновления.")
        for entry in manifest.base_files:
            installed_path = _inside_install(target_app_dir, entry.path)
            if (
                not os.path.isfile(installed_path)
                or os.path.getsize(installed_path) != entry.size
                or compute_file_sha256(installed_path) != entry.sha256
            ):
                raise ValueError(f"Файлы установки не совпадают с базовой версией: {entry.path}")
        _inside_install(target_app_dir, UPDATE_MANIFEST_NAME)
        extract_bundle_payload(working_bundle_path, manifest, stage_root)
        backup_targets(target_app_dir, manifest, backup_root)
        apply_removed_paths(target_app_dir, manifest.remove_paths, removed_files)
        install_payload_files(target_app_dir, manifest.files, stage_root, applied_files)
        write_release_manifest(target_app_dir, manifest)
    except Exception:
        changed = [*removed_files, *applied_files]
        if changed:
            try:
                rollback_update(target_app_dir, changed, backup_root)
            except OSError as exc:
                keep_session = True
                raise RuntimeError(f"Не удалось полностью восстановить установку. Копия файлов сохранена в {backup_root}") from exc
        if os.path.isfile(working_bundle_path):
            try:
                quarantine_bundle(working_bundle_path, workspace.failed_dir, suffix="failed")
            except OSError:
                keep_session = True
                LOGGER.warning("Could not archive a rejected package", exc_info=True)
        raise
    else:
        try:
            archive_path = quarantine_bundle(working_bundle_path, workspace.applied_dir, suffix="applied")
        except OSError:
            keep_session = True
            archive_path = working_bundle_path
            LOGGER.warning("Update installed, but the archive could not be moved", exc_info=True)
        return UpdateApplyResult(
            manifest=manifest,
            bundle_archive_path=archive_path,
            applied_files=tuple(applied_files),
            removed_files=tuple(removed_files),
        )
    finally:
        if not keep_session:
            shutil.rmtree(session_root, ignore_errors=True)


def resolve_current_app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.abspath(os.getcwd())


def default_restart_command(app_dir: str) -> List[str]:
    if getattr(sys, "frozen", False):
        return [os.path.join(os.path.abspath(app_dir), MAIN_EXE_NAME)]
    return [sys.executable, os.path.join(os.path.abspath(app_dir), "gui.py")]


def resolve_installed_version(app_dir: str) -> str:
    manifest_path = os.path.join(os.path.abspath(app_dir), UPDATE_MANIFEST_NAME)
    if os.path.exists(manifest_path):
        try:
            return load_update_manifest(manifest_path).target_version
        except Exception:
            LOGGER.warning("Failed to load installed manifest from %s", manifest_path, exc_info=True)
    return get_running_app_version()


def validate_manifest_for_install(manifest: UpdateManifest, current_version: str) -> None:
    if manifest.package_type == PACKAGE_TYPE_DELTA and manifest.base_version != current_version:
        raise ValueError("Delta update package does not match the installed version")
    if manifest.package_type == PACKAGE_TYPE_FULL and manifest.target_version == current_version:
        raise ValueError("Installed version already matches the update bundle")


def extract_bundle_payload(bundle_path: str, manifest: UpdateManifest, stage_root: str) -> None:
    with zipfile.ZipFile(bundle_path, "r") as archive:
        for entry in manifest.files:
            member_name = f"payload/{entry.path}"
            if archive.getinfo(member_name).file_size != entry.size:
                raise ValueError(f"Size mismatch for {entry.path}")
            target_path = os.path.join(stage_root, entry.path.replace("/", os.sep))
            os.makedirs(os.path.dirname(target_path), exist_ok=True)
            with archive.open(member_name, "r") as source, open(target_path, "wb") as target:
                shutil.copyfileobj(source, target)
            actual_sha = compute_file_sha256(target_path)
            actual_size = os.path.getsize(target_path)
            if actual_sha != entry.sha256 or actual_size != entry.size:
                raise ValueError(f"Hash mismatch for {entry.path}")


def backup_targets(app_dir: str, manifest: UpdateManifest, backup_root: str) -> None:
    backup_paths: List[str] = list(manifest.remove_paths)
    backup_paths.extend(entry.path for entry in manifest.files)
    for rel_path in sorted(set(backup_paths)):
        source_path = _inside_install(app_dir, rel_path)
        if not os.path.exists(source_path):
            continue
        backup_path = os.path.join(backup_root, rel_path.replace("/", os.sep))
        os.makedirs(os.path.dirname(backup_path), exist_ok=True)
        shutil.copy2(source_path, backup_path)


def apply_removed_paths(app_dir: str, remove_paths: Sequence[str], removed: List[str]) -> None:
    for rel_path in remove_paths:
        target_path = _inside_install(app_dir, rel_path)
        if os.path.exists(target_path):
            os.remove(target_path)
            removed.append(rel_path)
            prune_empty_parent_dirs(os.path.dirname(target_path), stop_at=os.path.abspath(app_dir))


def install_payload_files(app_dir: str, files: Sequence[UpdateFileEntry], stage_root: str, applied: List[str]) -> None:
    for entry in files:
        staged_path = os.path.join(stage_root, entry.path.replace("/", os.sep))
        target_path = _inside_install(app_dir, entry.path)
        install_staged_file(staged_path, target_path)
        applied.append(entry.path)


def install_staged_file(staged_path: str, target_path: str) -> None:
    target_dir = os.path.dirname(target_path)
    os.makedirs(target_dir, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".endohelper_update_", suffix=".tmp", dir=target_dir)
    os.close(fd)
    try:
        shutil.copy2(staged_path, tmp_path)
        os.replace(tmp_path, target_path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def rollback_update(app_dir: str, changed: Sequence[str], backup_root: str) -> None:
    failure = None
    for rel_path in reversed(changed):
        try:
            backup_path = os.path.join(backup_root, rel_path.replace("/", os.sep))
            target_path = _inside_install(app_dir, rel_path)
            if os.path.exists(backup_path):
                install_staged_file(backup_path, target_path)
            elif os.path.exists(target_path):
                os.remove(target_path)
                prune_empty_parent_dirs(os.path.dirname(target_path), stop_at=app_dir)
        except (OSError, ValueError) as exc:
            failure = exc
            LOGGER.exception("Update rollback could not restore a program file")
    if failure is not None:
        raise OSError("Rollback did not restore all files") from failure


def quarantine_bundle(bundle_path: str, target_dir: str, suffix: str) -> str:
    os.makedirs(target_dir, exist_ok=True)
    stem = Path(bundle_path).stem
    archive_name = f"{stem}-{suffix}.zip"
    target_path = os.path.join(target_dir, archive_name)
    return move_file(bundle_path, target_path)


def materialize_update_source(source: ResolvedUpdateSource, workspace: UpdateWorkspace) -> str:
    if not source.preserve_source:
        return source.bundle_path
    os.makedirs(workspace.pending_dir, exist_ok=True)
    source_path = os.path.abspath(source.bundle_path)
    target_path = os.path.join(workspace.pending_dir, os.path.basename(source_path))
    shutil.copy2(source_path, target_path)
    LOGGER.debug("Materialized preserved update source from %s to %s", source_path, target_path)
    return target_path


def move_file(source_path: str, target_path: str) -> str:
    source = os.path.abspath(source_path)
    target = os.path.abspath(target_path)
    if os.path.exists(target):
        os.remove(target)
    shutil.move(source, target)
    return target


def prune_empty_parent_dirs(path: str, stop_at: str) -> None:
    current = os.path.abspath(path)
    limit = os.path.abspath(stop_at)
    while current.startswith(limit) and current != limit:
        if os.path.isdir(current) and not os.listdir(current):
            os.rmdir(current)
            current = os.path.dirname(current)
            continue
        break


def parse_restart_command(payload: Optional[str]) -> List[str]:
    if not payload:
        return []
    raw = json.loads(payload)
    if not isinstance(raw, list):
        raise ValueError("restart_cmd_json must be a JSON list")
    command = [str(item).strip() for item in raw if str(item).strip()]
    if not command:
        raise ValueError("restart command is empty")
    return command


def format_update_confirmation_text(manifest: UpdateManifest, current_version: Optional[str]) -> str:
    installed_version = str(current_version or "").strip() or "неизвестно"
    changelog = manifest.changelog or "Список изменений не указан."
    return (
        "Будет установлено обновление EndoHelper.\n\n"
        "Версии:\n"
        f"{installed_version} -> {manifest.target_version}\n\n"
        "Изменения:\n"
        f"{changelog}\n\n"
        "Продолжить?"
    )


def ask_update_confirmation(title: str, text: str) -> bool:
    if os.name != "nt":
        LOGGER.info("%s: %s", title, text)
        return True
    try:
        import ctypes

        result = ctypes.windll.user32.MessageBoxW(None, str(text), str(title), 0x00000024)
        return result == 6
    except Exception:
        LOGGER.warning("Failed to show update confirmation dialog", exc_info=True)
        return False


def updater_child_environment() -> Dict[str, str]:
    env = os.environ.copy()
    # A new PyInstaller process must use its own executable or extraction directory.
    env.pop("_MEIPASS2", None)
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    return env


def restart_application(command: Sequence[str], app_dir: str) -> None:
    subprocess.Popen(
        list(command), cwd=os.path.abspath(app_dir), close_fds=True, env=updater_child_environment(),
    )


def show_update_message(title: str, text: str) -> None:
    if os.name != "nt":
        LOGGER.info("%s: %s", title, text)
        return
    try:
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, str(text), str(title), 0x00000040)
    except Exception:
        LOGGER.info("%s: %s", title, text)

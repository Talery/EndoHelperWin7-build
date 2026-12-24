from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from endohelper.core.errors import ValidationError
from endohelper.core.services.profile_service import iter_profiles


@dataclass(frozen=True)
class _RollbackEntry:
    kind: str
    target_path: str
    existed: bool
    backup_path: str


class _ImportTransaction:
    def __init__(self) -> None:
        self._temp_root = tempfile.mkdtemp(prefix="endohelper_import_tx_")
        self._entries: List[_RollbackEntry] = []
        self._tracked: set = set()

    def _backup_dest(self, kind: str, target_path: str) -> str:
        digest = hashlib.sha256(f"{kind}:{target_path}".encode("utf-8", errors="replace")).hexdigest()[:16]
        return os.path.join(self._temp_root, f"{kind}_{digest}")

    @staticmethod
    def _remove_path(path: str) -> None:
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
            return
        if os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass

    def backup_file(self, path: str) -> None:
        target = os.path.abspath(path)
        key = ("file", target)
        if key in self._tracked:
            return
        self._tracked.add(key)

        existed = os.path.isfile(target)
        backup = self._backup_dest("file", target)
        if existed:
            os.makedirs(os.path.dirname(backup), exist_ok=True)
            shutil.copy2(target, backup)
        self._entries.append(_RollbackEntry(kind="file", target_path=target, existed=existed, backup_path=backup))

    def backup_dir(self, path: str) -> None:
        target = os.path.abspath(path)
        key = ("dir", target)
        if key in self._tracked:
            return
        self._tracked.add(key)

        existed = os.path.isdir(target)
        backup = self._backup_dest("dir", target)
        if existed:
            shutil.copytree(target, backup)
        self._entries.append(_RollbackEntry(kind="dir", target_path=target, existed=existed, backup_path=backup))

    def rollback(self) -> None:
        for entry in reversed(self._entries):
            target = entry.target_path
            if entry.kind == "file":
                if entry.existed and os.path.isfile(entry.backup_path):
                    os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
                    shutil.copy2(entry.backup_path, target)
                else:
                    self._remove_path(target)
                continue

            if entry.kind == "dir":
                if entry.existed and os.path.isdir(entry.backup_path):
                    self._remove_path(target)
                    shutil.copytree(entry.backup_path, target)
                else:
                    self._remove_path(target)

    def close(self) -> None:
        shutil.rmtree(self._temp_root, ignore_errors=True)


def _known_profile_ids() -> Tuple[str, ...]:
    return tuple(spec.profile_id for spec in iter_profiles())


def _to_archive_path(path: str) -> str:
    return str(path or "").replace("\\", "/").strip("/")


def _sanitize_relative_archive_path(path: str) -> str:
    normalized = _to_archive_path(path)
    if not normalized:
        raise ValidationError("Bundle member has empty relative path")
    parts = normalized.split("/")
    safe_parts: List[str] = []
    for part in parts:
        if not part or part in (".", ".."):
            raise ValidationError(f"Unsafe bundle member path: {path}")
        if ":" in part:
            raise ValidationError(f"Unsafe bundle member path: {path}")
        safe_parts.append(part)
    return "/".join(safe_parts)


def _resolve_safe_target_path(target_dir: str, rel_path: str) -> str:
    safe_rel = _sanitize_relative_archive_path(rel_path)
    root = os.path.abspath(target_dir)
    target = os.path.abspath(os.path.join(root, *safe_rel.split("/")))
    try:
        common = os.path.commonpath([root, target])
    except Exception as e:
        raise ValidationError(f"Unsafe bundle target path: {rel_path}") from e
    if common != root:
        raise ValidationError(f"Unsafe bundle target path: {rel_path}")
    return target


def _extract_member_rel_path(member: str, base_prefix: str) -> str:
    clean_member = _to_archive_path(member)
    clean_prefix = _to_archive_path(base_prefix)
    if not clean_prefix:
        raise ValidationError("Bundle prefix is empty")
    wanted_prefix = f"{clean_prefix}/"
    if not clean_member.startswith(wanted_prefix):
        raise ValidationError(f"Bundle member is outside of expected prefix: {member}")
    rel = clean_member[len(wanted_prefix) :]
    return _sanitize_relative_archive_path(rel)


def _now_utc_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json_bytes(payload: Mapping) -> bytes:
    return json.dumps(dict(payload or {}), ensure_ascii=False, indent=2).encode("utf-8")


def _iter_files_recursive(base_dir: str) -> Iterable[Tuple[str, str]]:
    for root, _dirs, files in os.walk(base_dir):
        for file_name in files:
            full_path = os.path.join(root, file_name)
            rel = os.path.relpath(full_path, base_dir)
            yield full_path, rel


def _dedupe_profile_ids(profile_ids: Sequence[str]) -> Tuple[str, ...]:
    known = set(_known_profile_ids())
    result: List[str] = []
    for raw in profile_ids:
        value = str(raw or "").strip().lower()
        if not value:
            continue
        if value not in known:
            raise ValidationError(f"Unknown profile id in bundle request: {raw}")
        if value not in result:
            result.append(value)
    if not result:
        raise ValidationError("No profiles selected for bundle operation")
    return tuple(result)


def _normalize_import_mode(mode: str) -> str:
    value = str(mode or "").strip().lower()
    if value in ("merge", "replace"):
        return value
    raise ValidationError(f"Unsupported import mode: {mode}")


def _normalize_import_scopes(
    include_scopes: Optional[Sequence[str]],
    *,
    default_scopes: Tuple[str, ...],
) -> Tuple[str, ...]:
    if include_scopes is None:
        return default_scopes

    allowed = set(default_scopes)
    normalized: List[str] = []
    for raw in include_scopes:
        value = str(raw or "").strip().lower()
        if not value:
            continue
        if value not in allowed:
            raise ValidationError(f"Unsupported import scope: {raw}")
        if value not in normalized:
            normalized.append(value)

    if not normalized:
        raise ValidationError("No import scopes selected")
    return tuple(normalized)


def _read_manifest(zf: zipfile.ZipFile, *, manifest_path: str, schema_version: int) -> Dict[str, object]:
    try:
        raw = zf.read(manifest_path)
    except KeyError as e:
        raise ValidationError("Bundle is missing manifest.json") from e
    try:
        payload = json.loads(raw.decode("utf-8"))
    except Exception as e:
        raise ValidationError("Bundle manifest.json is invalid JSON") from e
    if not isinstance(payload, dict):
        raise ValidationError("Bundle manifest.json must contain an object")
    schema = payload.get("schema_version")
    if schema != schema_version:
        raise ValidationError(f"Unsupported bundle schema version: {schema}")
    return payload


def _validate_manifest(manifest: Mapping[str, object]) -> List[Dict[str, object]]:
    raw_profiles = manifest.get("profiles")
    if not isinstance(raw_profiles, list) or not raw_profiles:
        raise ValidationError("Bundle manifest has no profiles")

    known = set(_known_profile_ids())
    profiles: List[Dict[str, object]] = []
    for idx, row in enumerate(raw_profiles):
        if not isinstance(row, dict):
            raise ValidationError(f"Invalid profile entry at index {idx}")
        profile_id = str(row.get("profile_id", "")).strip().lower()
        if not profile_id:
            raise ValidationError(f"Profile entry {idx} has empty profile_id")
        if profile_id not in known:
            raise ValidationError(f"Unknown profile_id in bundle: {profile_id}")
        profiles.append(dict(row))
    return profiles


def _load_bundle_profile_rows(
    zf: zipfile.ZipFile,
    *,
    manifest_path: str,
    schema_version: int,
) -> List[Dict[str, object]]:
    manifest = _read_manifest(zf, manifest_path=manifest_path, schema_version=schema_version)
    return _validate_manifest(manifest)


def _build_manifest_files(files: Mapping[str, bytes]) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    for path in sorted(files.keys()):
        data = files[path]
        rows.append(
            {
                "path": path,
                "size": len(data),
                "sha256": _sha256_bytes(data),
            }
        )
    return rows


def _bundle_paths_for_profile(profile_id: str) -> Dict[str, str]:
    profile = str(profile_id or "").strip().lower()
    base = _to_archive_path(os.path.join("profiles", profile))
    return {
        "settings": _to_archive_path(os.path.join(base, "settings.json")),
        "replacements": _to_archive_path(os.path.join(base, "replacements.json")),
        "texts_dir": _to_archive_path(os.path.join(base, "protocol_texts")),
    }

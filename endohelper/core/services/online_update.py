"""Retrieve version-matched update bundles from the EndoHelper release repository."""
from __future__ import annotations

import json
import os
import re
import ssl
import tempfile
from contextlib import suppress
from dataclasses import dataclass
from hashlib import sha256
from http.client import HTTPException
from typing import Callable, ContextManager, BinaryIO, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

from endohelper.core.services.update_service import (
    PACKAGE_TYPE_DELTA,
    ensure_update_workspace,
    load_bundle_manifest,
    validate_manifest_for_install,
)

REPOSITORY = "Talery/EndoHelper-releases"
API_ROOT = f"https://api.github.com/repos/{REPOSITORY}"
DOWNLOAD_ROOT = f"https://github.com/{REPOSITORY}/releases/download"
RELEASE_PAGE_SIZE = 30
MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_PATCH_BYTES = 128 * 1024 * 1024
_ASSET_HOSTS = {
    "release-assets.githubusercontent.com",
    "objects.githubusercontent.com",
    "github-releases.githubusercontent.com",
}


class OnlineUpdateError(RuntimeError):
    """A release or download could not be used."""


@dataclass(frozen=True)
class AvailablePatch:
    base_version: str
    target_version: str
    size: int
    digest: str


@dataclass(frozen=True)
class AvailableUpdate:
    patch: Optional[AvailablePatch]
    latest_version: Optional[str]


class _ReleaseRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if (
            not req.full_url.startswith(f"{DOWNLOAD_ROOT}/")
            or target.scheme != "https"
            or target.hostname not in _ASSET_HOSTS
            or target.username is not None
            or target.port not in (None, 443)
        ):
            raise OnlineUpdateError("GitHub перенаправил загрузку на неподдерживаемый сервер.")
        return Request(newurl, headers={"User-Agent": "EndoHelperWin7"})


def _request(url: str, *, metadata: bool = False):
    headers = {"User-Agent": "EndoHelperWin7"}
    if metadata:
        headers["Accept"] = "application/vnd.github+json"
        headers["X-GitHub-Api-Version"] = "2022-11-28"
    opener = build_opener(_ReleaseRedirects(), HTTPSHandler(context=ssl.create_default_context()))
    try:
        return opener.open(Request(url, headers=headers), timeout=20)
    except HTTPError as exc:
        if exc.code in (403, 429):
            raise OnlineUpdateError("GitHub ограничил запросы. Повторите попытку позже.") from None
        raise OnlineUpdateError(f"GitHub не смог обработать запрос обновления (HTTP {exc.code}).") from None
    except (URLError, TimeoutError, OSError):
        raise OnlineUpdateError("Нет защищённого соединения с GitHub. Проверьте интернет и дату Windows.") from None


def _version(value: str) -> Optional[Tuple[int, int, int]]:
    match = re.fullmatch(r"v?(\d{1,5})\.(\d{1,5})(?:\.(\d{1,5}))?", value)
    if not match:
        return None
    major, minor, patch = match.groups()
    return int(major), int(minor), int(patch or "0")


def _render_version(version: Tuple[int, int, int]) -> str:
    return ".".join(map(str, version))


def _patch_name(base: str, target: str) -> str:
    return f"EndoHelper-{base}-to-{target}-delta-update.zip"


def check_for_patch(installed_version: str) -> AvailableUpdate:
    installed = _version(installed_version)
    if installed is None:
        raise OnlineUpdateError("Не удалось определить версию установленного Эндохелпера.")
    try:
        with _request(f"{API_ROOT}/releases?per_page={RELEASE_PAGE_SIZE}", metadata=True) as response:
            raw = response.read(MAX_JSON_BYTES + 1)
        if len(raw) > MAX_JSON_BYTES:
            raise OnlineUpdateError("Список выпусков GitHub слишком большой.")
        releases = json.loads(raw)
    except (HTTPException, OSError, ValueError):
        raise OnlineUpdateError("Не удалось прочитать список выпусков GitHub.") from None
    if not isinstance(releases, list):
        raise OnlineUpdateError("GitHub вернул неожиданный список выпусков.")

    latest = None
    best = None
    base = _render_version(installed)
    for release in releases:
        if not isinstance(release, dict) or release.get("draft") or release.get("prerelease"):
            continue
        tag = str(release.get("tag_name", ""))
        target = _version(tag)
        if target is None or tag != f"v{_render_version(target)}":
            continue
        latest = max(latest or target, target)
        if target <= installed or (best is not None and target <= best[0]):
            continue
        version = _render_version(target)
        name = _patch_name(base, version)
        assets = release.get("assets")
        if not isinstance(assets, list):
            continue
        for asset in assets:
            if not isinstance(asset, dict) or asset.get("name") != name or asset.get("state") != "uploaded":
                continue
            digest = str(asset.get("digest", ""))
            size = asset.get("size")
            if (
                type(size) is int and 0 < size <= MAX_PATCH_BYTES
                and re.fullmatch(r"sha256:[0-9a-f]{64}", digest)
            ):
                best = target, AvailablePatch(base, version, size, digest[7:])
                break
    return AvailableUpdate(best[1] if best else None, _render_version(latest) if latest else None)


def download_patch(patch: AvailablePatch) -> str:
    """Save a verified package outside the legacy automatic pending directory."""
    name = _patch_name(patch.base_version, patch.target_version)
    url = f"{DOWNLOAD_ROOT}/v{patch.target_version}/{name}"
    return save_verified_patch(patch, lambda: _request(url))


def save_verified_patch(patch: AvailablePatch, open_response: Callable[[], ContextManager[BinaryIO]]) -> str:
    """Общая проверка размера, SHA-256 и манифеста для обоих каналов."""
    workspace = ensure_update_workspace()
    download_dir = os.path.join(workspace.root, "downloads")
    os.makedirs(download_dir, exist_ok=True)
    fd, path = tempfile.mkstemp(prefix="EndoHelper-download-", suffix=".zip", dir=download_dir)
    complete = False
    try:
        checksum = sha256()
        length = 0
        with os.fdopen(fd, "wb") as output, open_response() as response:
            while True:
                chunk = response.read(256 * 1024)
                if not chunk:
                    break
                length += len(chunk)
                if length > patch.size:
                    raise OnlineUpdateError("Размер патча отличается от указанного в выпуске.")
                checksum.update(chunk)
                output.write(chunk)
        if length != patch.size or checksum.hexdigest() != patch.digest:
            raise OnlineUpdateError("Патч загружен не полностью или его контрольная сумма не совпадает.")
        manifest = load_bundle_manifest(path)
        validate_manifest_for_install(manifest, patch.base_version)
        if (
            manifest.package_type != PACKAGE_TYPE_DELTA
            or manifest.target_version != patch.target_version
            or not manifest.base_files
        ):
            raise OnlineUpdateError("Пакет не соответствует установленной версии.")
        complete = True
        return path
    except (HTTPException, OSError, ValueError):
        raise OnlineUpdateError("Не удалось прочитать или сохранить загруженный патч.") from None
    finally:
        if not complete:
            with suppress(OSError):
                os.remove(path)

"""Обновления Compact с выделенного HTTPS-сервера. Запросы без данных протокола."""
from __future__ import annotations

import ipaddress
import json
import re
import ssl
from contextlib import contextmanager
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
from typing import Optional, Tuple

from endohelper.core.services import online_update as online
from endohelper.core.services.update_service import resolve_current_app_dir

CHANNEL = "endohelper-compact-v1"
SERVER_FILE = "compact-server.json"
ROOT = "/endohelper/test/"
VERSION = re.compile(r"(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})-compact-test([1-9][0-9]{0,4})")


def version(value: str) -> Optional[Tuple[int, ...]]:
    match = VERSION.fullmatch(value)
    return tuple(map(int, match.groups())) if match else None


def server_config(path: Path) -> Tuple[str, ssl.SSLContext]:
    # Доверяем только сертификату из дистрибутива. Он не добавляется в Windows.
    try:
        if path.stat().st_size > 8192:
            raise ValueError()
        data = json.loads(path.read_text(encoding="utf-8"))
        if set(data) != {"host", "certificate"} or "PRIVATE KEY" in str(data):
            raise ValueError()
        host = str(ipaddress.IPv4Address(str(data["host"])))
        pem = data["certificate"]
        if not isinstance(pem, str) or pem.count("-----BEGIN CERTIFICATE-----") != 1:
            raise ValueError()
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_verify_locations(cadata=pem)
        return host, context
    except (OSError, ValueError, TypeError, KeyError):
        raise online.OnlineUpdateError("Нужен файл compact-server.json из полной тестовой сборки.") from None


@contextmanager
def _request(name: str):
    host, context = server_config(Path(resolve_current_app_dir()) / SERVER_FILE)
    connection = HTTPSConnection(host, 8443, timeout=15, context=context)
    try:
        connection.request("GET", ROOT + name, headers={"User-Agent": "EndoHelper-Compact"})
        with connection.getresponse() as response:
            if response.status != 200:
                raise online.OnlineUpdateError(f"Сервер тестовых обновлений ответил HTTP {response.status}.")
            yield response
    except ssl.SSLError:
        raise online.OnlineUpdateError("Не удалось проверить сертификат сервера. Проверьте дату Windows.") from None
    except (HTTPException, OSError):
        raise online.OnlineUpdateError("Сервер тестовых обновлений недоступен. Повторите попытку позже.") from None
    finally:
        connection.close()


def select_patch(installed: str, index: dict) -> online.AvailableUpdate:
    current = version(installed)
    if not current:
        raise online.OnlineUpdateError("Для тестового канала нужна сборка Compact TEST 5 или новее.")
    if not isinstance(index, dict) or index.get("channel") != CHANNEL or not isinstance(index.get("releases"), list):
        raise online.OnlineUpdateError("Неверный канал обновлений.")
    latest = best = None
    for release in index["releases"]:
        if not isinstance(release, dict):
            continue
        target = release.get("version")
        key = version(target) if isinstance(target, str) else None
        if not key:
            continue
        latest = max(latest or (key, target), (key, target))
        if key <= current or (best and key <= best[0]):
            continue
        patches = release.get("patches")
        item = patches.get(installed) if isinstance(patches, dict) else None
        if not isinstance(item, dict):
            continue
        size, digest = item.get("size"), item.get("sha256")
        if (type(size) is int and 0 < size <= online.MAX_PATCH_BYTES
                and isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest)):
            best = key, online.AvailablePatch(installed, target, size, digest)
    if latest is None:
        raise online.OnlineUpdateError("На сервере пока нет тестовых выпусков.")
    return online.AvailableUpdate(best[1] if best else None, latest[1] if latest[0] > current else installed)


def check_for_patch(installed: str) -> online.AvailableUpdate:
    with _request("index.json") as response:
        raw = response.read(online.MAX_JSON_BYTES + 1)
    try:
        if len(raw) > online.MAX_JSON_BYTES:
            raise ValueError()
        return select_patch(installed, json.loads(raw))
    except (ValueError, RecursionError):
        raise online.OnlineUpdateError("Не удалось прочитать список тестовых обновлений.") from None


def download_patch(patch: online.AvailablePatch) -> str:
    base, target = version(patch.base_version), version(patch.target_version)
    if not base or not target or target <= base:
        raise online.OnlineUpdateError("Неверная версия тестового пакета.")
    name = f"EndoHelper-{patch.base_version}-to-{patch.target_version}-delta-update.zip"
    return online.save_verified_patch(patch, lambda: _request(name))

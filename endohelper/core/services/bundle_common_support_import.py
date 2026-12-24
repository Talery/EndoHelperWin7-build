from __future__ import annotations

import json
import os
import shutil
import zipfile
from typing import Dict, Mapping, Sequence

from endohelper.config.atomic_io import atomic_write_json
from endohelper.config.replacements_store import (
    normalize_replacements_payload,
)
from endohelper.config.settings_store import normalize_settings
from endohelper.core.errors import ValidationError

import endohelper.core.services.bundle_common_support_core as _core


def _save_settings_payload(path: str, payload: Mapping) -> None:
    data = normalize_settings(payload)
    atomic_write_json(path, data, ensure_ascii=False, indent=2)


def _save_replacements_payload(path: str, payload: Mapping) -> None:
    data = normalize_replacements_payload(payload)
    atomic_write_json(path, data, ensure_ascii=False, indent=2)


def _load_json_from_bundle(
    zf: zipfile.ZipFile,
    path: str,
    default: Mapping,
    *,
    required: bool = False,
    kind: str = "JSON payload",
) -> Dict:
    archive_path = _core._to_archive_path(path)
    if not archive_path:
        if required:
            raise ValidationError(f"Bundle {kind} path is empty")
        return dict(default or {})
    try:
        raw = zf.read(archive_path)
    except KeyError as e:
        if required:
            raise ValidationError(f"Bundle is missing required {kind}: {archive_path}") from e
        return dict(default or {})
    try:
        decoded = raw.decode("utf-8")
    except Exception as e:
        if required:
            raise ValidationError(f"Bundle {kind} is not valid UTF-8: {archive_path}") from e
        return dict(default or {})
    try:
        data = json.loads(decoded)
    except Exception as e:
        if required:
            raise ValidationError(f"Bundle {kind} is invalid JSON: {archive_path}") from e
        return dict(default or {})
    if isinstance(data, dict):
        return dict(data)
    if required:
        raise ValidationError(f"Bundle {kind} must be an object: {archive_path}")
    return dict(default or {})


def _merge_replacements(existing_payload: Mapping, incoming_payload: Mapping) -> Dict[str, Dict[str, str]]:
    existing = normalize_replacements_payload(existing_payload)
    incoming = normalize_replacements_payload(incoming_payload)
    merged: Dict[str, Dict[str, str]] = {}
    for key in ("device", "doctor", "nurse"):
        base = dict(existing.get(key, {}))
        base.update(incoming.get(key, {}))
        merged[key] = base
    return merged


def _iter_bundle_members(zf: zipfile.ZipFile, prefix: str) -> list:
    clean_prefix = _core._to_archive_path(prefix)
    if not clean_prefix:
        return []
    members = []
    for name in zf.namelist():
        normalized_name = _core._to_archive_path(name)
        if normalized_name.endswith("/"):
            continue
        if not normalized_name.startswith(f"{clean_prefix}/"):
            continue
        _core._extract_member_rel_path(name, clean_prefix)
        members.append(name)
    return members


def _import_texts_from_bundle(
    zf: zipfile.ZipFile,
    members: Sequence[str],
    base_prefix: str,
    target_dir: str,
    mode: str,
) -> int:
    if mode == "replace" and os.path.isdir(target_dir):
        try:
            shutil.rmtree(target_dir)
        except Exception:
            pass

    if not members:
        return 0

    os.makedirs(target_dir, exist_ok=True)
    written = 0
    for member in members:
        rel = _core._extract_member_rel_path(member, base_prefix)
        target_path = _core._resolve_safe_target_path(target_dir, rel)
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        try:
            with open(target_path, "wb") as f:
                f.write(zf.read(member))
            written += 1
        except Exception:
            continue
    return written

from __future__ import annotations

import json
import os
from typing import Dict, Mapping, Tuple

from endohelper.config.replacements_store import normalize_replacements_payload

import endohelper.core.services.bundle_common_support_core as _core


def _shorten_text(value: str, max_len: int = 180) -> str:
    text = str(value or "")
    if len(text) <= max_len:
        return text
    return f"{text[: max_len - 1]}…"


def _display_value(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list, tuple, set)):
        try:
            return _shorten_text(json.dumps(value, ensure_ascii=False, sort_keys=True))
        except Exception:
            return _shorten_text(str(value))
    return _shorten_text(str(value))


def _diff_flat_maps(existing: Mapping, incoming: Mapping) -> Tuple[int, int, int]:
    old_map = dict(existing or {})
    new_map = dict(incoming or {})
    added = sum(1 for key in new_map.keys() if key not in old_map)
    updated = sum(
        1
        for key, value in new_map.items()
        if key in old_map and old_map.get(key) != value
    )
    removed = sum(1 for key in old_map.keys() if key not in new_map)
    return added, updated, removed


def _flatten_mapping_for_diff(value: object, prefix: str = "") -> Dict[str, str]:
    if not isinstance(value, Mapping):
        if not prefix:
            return {}
        return {prefix: _display_value(value)}

    result: Dict[str, str] = {}
    for raw_key in sorted(value.keys(), key=lambda item: str(item)):
        key = str(raw_key or "").strip()
        if not key:
            continue
        child = value.get(raw_key)
        child_prefix = f"{prefix}.{key}" if prefix else key
        if isinstance(child, Mapping):
            nested = _flatten_mapping_for_diff(child, child_prefix)
            if nested:
                result.update(nested)
            else:
                result[child_prefix] = "{}"
            continue
        result[child_prefix] = _display_value(child)
    return result


def _flatten_replacements_for_diff(payload: Mapping) -> Dict[str, str]:
    normalized = normalize_replacements_payload(payload)
    result: Dict[str, str] = {}
    for scope in ("device", "doctor", "nurse"):
        mapping = normalized.get(scope, {})
        for raw_key in sorted(mapping.keys(), key=lambda item: str(item)):
            key = str(raw_key or "").strip()
            if not key:
                continue
            result[f"{scope}.{key}"] = _display_value(mapping.get(raw_key))
    return result


def _blob_signature(data: bytes) -> str:
    return f"{len(data)} B | {_core._sha256_bytes(data)[:12]}"


def _collect_existing_text_files(base_dir: str) -> Dict[str, str]:
    if not os.path.isdir(base_dir):
        return {}
    result: Dict[str, str] = {}
    for full_path, rel_path in _core._iter_files_recursive(base_dir):
        rel = _core._to_archive_path(rel_path)
        if not rel:
            continue
        result[rel] = full_path
    return result


def _collect_existing_text_signatures(base_dir: str) -> Dict[str, str]:
    paths = _collect_existing_text_files(base_dir)
    result: Dict[str, str] = {}
    for rel, full_path in paths.items():
        try:
            with open(full_path, "rb") as f:
                result[rel] = _blob_signature(f.read())
        except Exception:
            result[rel] = "read error"
    return result

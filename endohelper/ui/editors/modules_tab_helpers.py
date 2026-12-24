from __future__ import annotations

import os
from typing import Callable, Dict, List, Mapping, MutableMapping, Sequence, Tuple

from endohelper.ui.editors.constants import DEFAULT_SECTION_MODULE_FILE, MODULE_FILES, section_for_module_file
from endohelper.ui.editors.tab_common import (
    resolve_existing_path,
    resolve_file_options as _resolve_file_options,
    selected_option_filename,
    selected_option_label,
)


def resolve_file_options(raw_options, fallback_files: Sequence[str] = MODULE_FILES) -> List[Tuple[str, str]]:
    return _resolve_file_options(raw_options, fallback_files)


def selected_section(filename: str, section_module_files: Mapping[str, str]) -> str:
    resolved_section = section_for_module_file(filename, section_module_files or {})
    if resolved_section:
        return resolved_section
    return str(filename or "").replace("_modules.json", "")


def resolve_existing_module_path(
    filename: str,
    path_resolver: Callable[[str], str],
    section_module_files: Mapping[str, str],
    path_exists: Callable[[str], bool] = os.path.exists,
) -> Tuple[str, str]:
    return resolve_existing_path(
        filename,
        path_resolver=path_resolver,
        resolve_section=lambda name: section_for_module_file(name, section_module_files or {}),
        legacy_name_for_section=lambda section: str(DEFAULT_SECTION_MODULE_FILE.get(section, "") or ""),
        path_exists=path_exists,
    )


def normalize_modules_data(data) -> Dict[str, Dict[str, dict]]:
    payload = data if isinstance(data, dict) else {}
    modules = payload.get("modules", {})
    if not isinstance(modules, dict):
        modules = {}
    payload["modules"] = modules
    return payload


def rebuild_modules_dict_by_order(
    mod_data: MutableMapping[str, object],
    mod_items_order: Sequence[str],
) -> Tuple[List[str], Dict[str, dict]]:
    raw_mods = mod_data.get("modules", {})
    mods = raw_mods if isinstance(raw_mods, dict) else {}
    ordered: Dict[str, dict] = {}
    seen = set()
    for key in mod_items_order:
        name = str(key or "").strip()
        if not name or name in seen:
            continue
        if name in mods and isinstance(mods.get(name), dict):
            ordered[name] = mods.get(name)  # type: ignore[assignment]
            seen.add(name)
    for raw_name, payload in mods.items():
        name = str(raw_name or "").strip()
        if not name or name in seen or not isinstance(payload, dict):
            continue
        ordered[name] = payload
        seen.add(name)
    mod_data["modules"] = ordered
    return list(ordered.keys()), ordered


def normalize_patch_op(op: str) -> str:
    normalized = str(op or "append_field").strip()
    if normalized == "insert":
        return "insert_text"
    if normalized in ("append_field", "set_field", "insert_text"):
        return normalized
    return "append_field"


def build_patch_label(patch: Mapping[str, object]) -> str:
    op = normalize_patch_op(str(patch.get("op") or "append_field"))
    field = str(patch.get("field") or "").strip()
    value = str(patch.get("value") or "").strip()
    if op == "insert_text":
        label = "insert: (в курсор)"
    else:
        op_label = "append" if op == "append_field" else "set"
        label = f"{op_label}: {field or '(поле не задано)'}"
    if value:
        snippet = " ".join(value.split())
        if len(snippet) > 40:
            snippet = snippet[:40] + "..."
        label += f" - {snippet}"
    return label


def default_patch_field(available_vars: Sequence[str], fallback: str = "") -> str:
    if available_vars:
        return str(available_vars[0] or "").strip()
    return str(fallback or "").strip()


def ensure_patch_list(raw_patches, available_vars: Sequence[str], fallback_field: str = "") -> List[dict]:
    patches = [dict(patch) for patch in (raw_patches or []) if isinstance(patch, dict)]
    if patches:
        return patches
    return [
        {
            "op": "append_field",
            "field": default_patch_field(available_vars, fallback=fallback_field),
            "value": "",
        }
    ]

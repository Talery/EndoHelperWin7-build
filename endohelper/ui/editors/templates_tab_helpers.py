from __future__ import annotations

import os
from typing import Callable, Dict, List, Mapping, Sequence, Tuple

from endohelper.ui.editors.constants import DEFAULT_SECTION_TEMPLATE_FILE, TEMPLATE_FILES, section_for_template_file
from endohelper.ui.editors.tab_common import (
    resolve_existing_path,
    resolve_file_options as _resolve_file_options,
    selected_option_filename,
    selected_option_label,
)

_SECTIONS = ("esophagus", "stomach", "duodenum")


def resolve_file_options(raw_options, fallback_files: Sequence[str] = TEMPLATE_FILES) -> List[Tuple[str, str]]:
    return _resolve_file_options(raw_options, fallback_files)


def normalize_base_defaults(data) -> Dict[str, str]:
    payload = data if isinstance(data, dict) else {}
    raw = payload.get("__base_default__", {})
    if not isinstance(raw, dict):
        return {}
    out: Dict[str, str] = {}
    for section in _SECTIONS:
        key = str(raw.get(section, "") or "").strip()
        if key:
            out[section] = key
    return out


def fallback_default_key(keys: Sequence[str]) -> str:
    normalized = [str(item or "").strip() for item in (keys or []) if str(item or "").strip()]
    if "Норма" in normalized:
        return "Норма"
    return normalized[0] if normalized else ""


def is_variant_default_base(base_defaults_by_section: Mapping[str, str], section: str, key: str) -> bool:
    if not section or not key:
        return False
    return str(base_defaults_by_section.get(section, "") or "").strip() == str(key or "").strip()


def set_variant_default_base(base_defaults_by_section: Mapping[str, str], section: str, key: str, enabled: bool) -> Dict[str, str]:
    out = dict(base_defaults_by_section or {})
    section_key = str(section or "").strip()
    variant_key = str(key or "").strip()
    if not section_key or not variant_key:
        return out
    if enabled:
        out[section_key] = variant_key
        return out
    if out.get(section_key) == variant_key:
        out.pop(section_key, None)
    return out


def rename_base_default_variant(
    base_defaults_by_section: Mapping[str, str],
    section: str,
    old_key: str,
    new_key: str,
) -> Dict[str, str]:
    out = dict(base_defaults_by_section or {})
    section_key = str(section or "").strip()
    if not section_key:
        return out
    if out.get(section_key) == str(old_key or "").strip():
        out[section_key] = str(new_key or "").strip()
    return out


def drop_base_default_variant(
    base_defaults_by_section: Mapping[str, str],
    section: str,
    key: str,
    fallback_key: str,
) -> Dict[str, str]:
    out = dict(base_defaults_by_section or {})
    section_key = str(section or "").strip()
    target_key = str(key or "").strip()
    if not section_key or out.get(section_key) != target_key:
        return out
    normalized_fallback = str(fallback_key or "").strip()
    if normalized_fallback and normalized_fallback != target_key:
        out[section_key] = normalized_fallback
    else:
        out.pop(section_key, None)
    return out


def normalize_conclusion_aliases(data) -> Dict[str, Dict[str, str]]:
    raw = data if isinstance(data, dict) else {}
    out: Dict[str, Dict[str, str]] = {}
    for section in _SECTIONS:
        section_map = raw.get(section, {})
        if not isinstance(section_map, dict):
            continue
        normalized: Dict[str, str] = {}
        for raw_key, raw_alias in section_map.items():
            key = str(raw_key or "").strip()
            if not key:
                continue
            alias = str(raw_alias or "").strip()
            if not alias:
                continue
            normalized[key] = alias
        if normalized:
            out[section] = normalized
    return out


def selected_section(filename: str, section_template_files: Mapping[str, str]) -> str:
    section = section_for_template_file(filename, section_template_files or {})
    if section:
        return section
    target = str(filename or "").strip().lower()
    for key, default_name in DEFAULT_SECTION_TEMPLATE_FILE.items():
        if str(default_name or "").strip().lower() == target:
            return key
    return ""


def is_variant_included_in_conclusion(
    conclusion_aliases_by_section: Mapping[str, Dict[str, str]],
    section: str,
    key: str,
) -> bool:
    if not section or not key:
        return False
    section_map = conclusion_aliases_by_section.get(section, {})
    return key in section_map


def set_variant_included_in_conclusion(
    conclusion_aliases_by_section: Mapping[str, Dict[str, str]],
    section: str,
    key: str,
    enabled: bool,
) -> Dict[str, Dict[str, str]]:
    out = {name: dict(mapping or {}) for name, mapping in (conclusion_aliases_by_section or {}).items()}
    section_key = str(section or "").strip()
    variant_key = str(key or "").strip()
    if not section_key or not variant_key:
        return out
    section_map = dict(out.get(section_key, {}) or {})
    if enabled:
        section_map[variant_key] = str(section_map.get(variant_key, "") or "").strip() or variant_key
    else:
        section_map.pop(variant_key, None)
    if section_map:
        out[section_key] = section_map
    else:
        out.pop(section_key, None)
    return out


def rename_conclusion_variant(
    conclusion_aliases_by_section: Mapping[str, Dict[str, str]],
    section: str,
    old_key: str,
    new_key: str,
) -> Dict[str, Dict[str, str]]:
    out = {name: dict(mapping or {}) for name, mapping in (conclusion_aliases_by_section or {}).items()}
    section_key = str(section or "").strip()
    old_variant = str(old_key or "").strip()
    new_variant = str(new_key or "").strip()
    if not section_key or not old_variant or not new_variant or old_variant == new_variant:
        return out
    section_map = dict(out.get(section_key, {}) or {})
    if old_variant not in section_map:
        return out
    alias = str(section_map.pop(old_variant, "") or "").strip()
    if not alias or alias == old_variant:
        alias = new_variant
    section_map[new_variant] = alias
    if section_map:
        out[section_key] = section_map
    else:
        out.pop(section_key, None)
    return out


def resolve_existing_template_path(
    filename: str,
    path_resolver: Callable[[str], str],
    section_template_files: Mapping[str, str],
    path_exists: Callable[[str], bool] = os.path.exists,
) -> Tuple[str, str]:
    return resolve_existing_path(
        filename,
        path_resolver=path_resolver,
        resolve_section=lambda name: section_for_template_file(name, section_template_files or {}),
        legacy_name_for_section=lambda section: str(DEFAULT_SECTION_TEMPLATE_FILE.get(section, "") or ""),
        path_exists=path_exists,
    )

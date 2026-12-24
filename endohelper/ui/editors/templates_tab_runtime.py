from __future__ import annotations

from typing import Dict, List, Tuple

from endohelper.core.services.protocol_service import load_template_variants
from endohelper.ui.editors.constants import CONCLUSION_ALIASES_FILE, DEFAULTS_FILE, TEMPLATE_FILES
from endohelper.ui.editors.io_helpers import read_json, read_text, write_json, write_text
from endohelper.ui.editors.templates_tab_helpers import (
    drop_base_default_variant,
    fallback_default_key,
    is_variant_default_base,
    is_variant_included_in_conclusion,
    normalize_base_defaults,
    normalize_conclusion_aliases,
    rename_base_default_variant,
    rename_conclusion_variant,
    resolve_existing_template_path,
    resolve_file_options,
    selected_option_filename,
    selected_option_label,
    selected_section,
    set_variant_default_base,
    set_variant_included_in_conclusion,
)


def resolve_tab_file_options(tab) -> List[Tuple[str, str]]:
    getter = getattr(tab.owner, "get_template_file_options", None)
    if callable(getter):
        try:
            return resolve_file_options(getter() or [], TEMPLATE_FILES)
        except Exception:
            pass
    return resolve_file_options([], TEMPLATE_FILES)


def selected_tab_filename(tab) -> str:
    return selected_option_filename(
        selected_value=str(tab.tpl_file_var.get() or ""),
        options=tab._tpl_options,
        default_filename=tab._default_filename,
    )


def selected_tab_label(tab) -> str:
    return selected_option_label(
        selected_value=str(tab.tpl_file_var.get() or ""),
        options=tab._tpl_options,
    )


def conclusion_aliases_path(tab) -> str:
    return tab.owner._path(CONCLUSION_ALIASES_FILE)


def defaults_path(tab) -> str:
    return tab.owner._path(DEFAULTS_FILE)


def read_json_file(path: str):
    return read_json(path)


def write_json_file(path: str, payload) -> None:
    write_json(path, payload)


def write_text_file(path: str, text: str) -> None:
    write_text(path, text)


def load_template_variants_file(path: str) -> Dict[str, str]:
    return load_template_variants(path)


def load_base_defaults(tab) -> Dict[str, str]:
    return normalize_base_defaults(read_json(defaults_path(tab)))


def persist_base_defaults(tab) -> None:
    path = defaults_path(tab)
    payload = read_json(path)
    if not isinstance(payload, dict):
        payload = {}
    if tab.base_defaults_by_section:
        payload["__base_default__"] = dict(tab.base_defaults_by_section)
    else:
        payload.pop("__base_default__", None)
    write_json(path, payload)


def fallback_default_variant_key(tab, section: str) -> str:
    _ = section
    return fallback_default_key(tab.tpl_items_order or [])


def default_base_checked(tab) -> bool:
    var = getattr(tab, "default_base_var", None)
    if var is None or not hasattr(var, "get"):
        return False
    try:
        return bool(var.get())
    except Exception:
        return False


def selected_tab_section(tab) -> str:
    return selected_section(
        filename=selected_tab_filename(tab),
        section_template_files=getattr(tab.owner, "section_template_files", {}) or {},
    )


def variant_is_default_base(tab, section: str, key: str) -> bool:
    return is_variant_default_base(tab.base_defaults_by_section, section, key)


def set_default_base_variant(tab, section: str, key: str, enabled: bool) -> None:
    tab.base_defaults_by_section = set_variant_default_base(
        tab.base_defaults_by_section,
        section,
        key,
        enabled,
    )


def rename_default_base_variant(tab, section: str, old_key: str, new_key: str) -> None:
    tab.base_defaults_by_section = rename_base_default_variant(
        tab.base_defaults_by_section,
        section,
        old_key,
        new_key,
    )


def drop_default_base_variant(tab, section: str, key: str) -> None:
    tab.base_defaults_by_section = drop_base_default_variant(
        tab.base_defaults_by_section,
        section,
        key,
        fallback_default_variant_key(tab, section),
    )


def variant_included_in_conclusion(tab, section: str, key: str) -> bool:
    return is_variant_included_in_conclusion(tab.conclusion_aliases_by_section, section, key)


def set_conclusion_variant(tab, section: str, key: str, enabled: bool) -> None:
    tab.conclusion_aliases_by_section = set_variant_included_in_conclusion(
        tab.conclusion_aliases_by_section,
        section,
        key,
        enabled,
    )


def rename_conclusion_variant_key(tab, section: str, old_key: str, new_key: str) -> None:
    tab.conclusion_aliases_by_section = rename_conclusion_variant(
        tab.conclusion_aliases_by_section,
        section,
        old_key,
        new_key,
    )


def resolve_existing_path_for_tab(tab, filename: str) -> Tuple[str, str]:
    return resolve_existing_template_path(
        filename=filename,
        path_resolver=tab.owner._path,
        section_template_files=getattr(tab.owner, "section_template_files", {}) or {},
    )


def raw_file_text(tab, filename: str) -> str:
    path, _source_name = resolve_existing_path_for_tab(tab, filename)
    return read_text(path)

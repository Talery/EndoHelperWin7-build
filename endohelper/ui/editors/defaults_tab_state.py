from typing import Optional

from endohelper.ui.editors.constants import DEFAULTS_FILE, SECTIONS
from endohelper.ui.editors.io_helpers import read_json, write_json

_RESERVED_DEFAULTS_PREFIX = "__"


def _merge_reserved_defaults_metadata(path: str, payload: dict) -> dict:
    merged = dict(payload or {})
    for key in list(merged.keys()):
        if str(key or "").strip().startswith(_RESERVED_DEFAULTS_PREFIX):
            merged.pop(key, None)

    stored = read_json(path)
    if not isinstance(stored, dict):
        return merged

    for key, value in stored.items():
        if str(key or "").strip().startswith(_RESERVED_DEFAULTS_PREFIX):
            merged[key] = value
    return merged


def load_defaults_file(tab, *, tab_id: str, ui) -> None:
    path = tab.owner._path(DEFAULTS_FILE)
    data = read_json(path)
    tab.data = data if isinstance(data, dict) else {}

    for sec in set(list(SECTIONS) + tab._sections):
        if sec not in tab.data or not isinstance(tab.data.get(sec), dict):
            tab.data[sec] = {}

    refresh_defaults_table(tab)
    tab.owner.clear_dirty(tab_id)
    tab.owner._set_status(ui["loaded"], ok=True)
    tab.owner.schedule_preview_refresh()


def save_defaults_file(tab, *, tab_id: str, ui) -> None:
    path = tab.owner._path(DEFAULTS_FILE)
    try:
        write_json(path, _merge_reserved_defaults_metadata(path, tab.data))
        tab.owner.clear_dirty(tab_id)
        tab.owner._set_status(ui["saved"], ok=True)
    except Exception as err:
        tab.owner._set_status(ui["save_error"].format(err=err), ok=False)


def refresh_defaults_table(tab) -> None:
    sec = tab._selected_section()
    if sec not in tab.data:
        tab.data[sec] = {}

    vars_list = tab.available_vars_by_section.get(sec, []) or []
    tab.vars_label.configure(text=tab._vars_caption(vars_list))

    for iid in tab.tree.get_children():
        tab.tree.delete(iid)

    section_defaults = tab.data.get(sec, {}) or {}
    for key in sorted(section_defaults.keys(), key=lambda item: item.lower()):
        tab.tree.insert("", "end", values=(key, str(section_defaults.get(key, ""))))
    tab.owner.schedule_preview_refresh()


def selected_field(tree) -> Optional[str]:
    selected_rows = tree.selection()
    if not selected_rows:
        return None
    values = tree.item(selected_rows[0]).get("values") or []
    return str(values[0]) if values else None


def add_defaults_row(tab, *, tab_id: str, ui) -> None:
    sec = tab._selected_section()
    section_defaults = tab.data.get(sec, {}) or {}
    vars_list = tab.available_vars_by_section.get(sec, []) or []

    preferred = vars_list[0] if vars_list else "NEW_FIELD"
    name = preferred
    idx = 1
    while name in section_defaults:
        idx += 1
        name = f"{preferred}_{idx}"

    section_defaults[name] = ""
    tab.data[sec] = section_defaults
    refresh_defaults_table(tab)
    tab.owner.mark_dirty(tab_id)
    tab.owner._set_status(ui["field_added"].format(field=name), ok=True)


def delete_defaults_row(tab, *, tab_id: str, ui) -> None:
    sec = tab._selected_section()
    field = tab._selected_field()
    if not field:
        tab.owner._set_status(ui["field_missing"], ok=False)
        return

    section_defaults = tab.data.get(sec, {}) or {}
    section_defaults.pop(field, None)
    tab.data[sec] = section_defaults
    refresh_defaults_table(tab)
    tab.owner.mark_dirty(tab_id)
    tab.owner._set_status(ui["field_deleted"].format(field=field), ok=True)

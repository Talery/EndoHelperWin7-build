from endohelper.ui.editors.io_helpers import read_json, write_json
from endohelper.ui.editors.modules_tab_helpers import normalize_modules_data


def load_modules_file(tab) -> None:
    filename = tab._selected_filename()
    label = tab._selected_label() or filename
    path, source_name = tab._resolve_existing_module_path(filename)

    tab.mod_data = normalize_modules_data(read_json(path))
    mods = tab.mod_data.get("modules", {}) or {}
    tab.mod_items_order = [str(name) for name in mods.keys() if str(name).strip()]
    tab._sync_modules_list()

    tab.current_key = None
    tab._draft_by_key = {}
    tab._clear_form()

    if tab.mod_items_order:
        tab._select_list_index(0)
        tab.on_select()

    tab.owner.clear_dirty(tab.TAB_ID)
    source_hint = ""
    if source_name and source_name != filename:
        source_hint = f" (legacy source: {source_name})"
    tab.owner._set_status(
        f"{label}: загружено модулей: {len(tab.mod_items_order)}{source_hint}",
        ok=True,
    )
    sync_hints = getattr(tab.owner, "_sync_module_placeholder_hints", None)
    if callable(sync_hints):
        try:
            sync_hints()
        except Exception:
            pass
    tab.owner.schedule_preview_refresh()


def save_modules_file(tab) -> None:
    tab.save_current(silent=True)
    tab._rebuild_modules_dict_by_order()

    filename = tab._selected_filename()
    label = tab._selected_label() or filename
    path = tab.owner._path(filename)
    try:
        write_json(path, tab.mod_data)
        tab.owner.clear_dirty(tab.TAB_ID)
        tab.owner._set_status(f"{label}: файл сохранён (.bak создан).", ok=True)
    except Exception as err:
        tab.owner._set_status(f"{label}: ошибка сохранения: {err}", ok=False)

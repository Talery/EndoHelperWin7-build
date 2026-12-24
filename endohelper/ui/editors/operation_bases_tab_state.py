from __future__ import annotations

import tkinter as tk
from typing import List, Optional

from endohelper.core.services.operation_service import (
    OperationBase,
    OperationBasesPayload,
    load_operation_bases,
    save_operation_bases,
)
from endohelper.ui.editors.tab_common import select_list_index, sync_listbox


def _list_titles(tab) -> List[str]:
    return [str(getattr(item, "title", "") or "") for item in getattr(tab, "items", [])]


def set_text(tab, widget: tk.Text, value: str) -> None:
    widget.delete("1.0", "end")
    widget.insert("1.0", str(value or ""))


def get_text(_tab, widget: tk.Text) -> str:
    return str(widget.get("1.0", "end") or "").rstrip()


def selected_index(tab) -> Optional[int]:
    selection = tab.lst.curselection()
    if not selection:
        return None
    idx = int(selection[0])
    if idx < 0 or idx >= len(tab.items):
        return None
    return idx


def select_index(tab, idx: int) -> None:
    titles = _list_titles(tab)
    if idx < 0 or idx >= len(titles):
        return
    tab._suspend_select = True
    try:
        select_list_index(tab.lst, titles, idx)
    finally:
        tab._suspend_select = False
    tab.current_index = idx
    tab._load_current_to_form()


def reload_list(tab) -> None:
    sync_listbox(tab.lst, _list_titles(tab))


def clear_form(tab) -> None:
    tab.title_var.set("")
    tab.table_source_id_var.set("")
    tab.service_code_var.set("")
    tab.operation_name_var.set("")
    tab.main_disease_var.set("")
    tab._set_text(tab.txt_operation_description, "")
    tab._set_text(tab.txt_operation_course, "")
    tab._set_text(tab.txt_medical_devices, "")


def load_current_to_form(tab) -> None:
    idx = tab.current_index
    if idx is None or idx < 0 or idx >= len(tab.items):
        tab._clear_form()
        return
    item = tab.items[idx]
    tab.title_var.set(item.title)
    tab.table_source_id_var.set(
        tab._table_source_id_to_display.get(
            str(getattr(item, "table_source_id", "") or ""),
            str(getattr(item, "table_source_id", "") or ""),
        )
    )
    tab.service_code_var.set(item.service_code)
    tab.operation_name_var.set(item.operation_name)
    tab.main_disease_var.set(item.main_disease)
    tab._set_text(tab.txt_operation_description, item.operation_description)
    tab._set_text(tab.txt_operation_course, item.operation_course)
    tab._set_text(tab.txt_medical_devices, item.medical_devices)


def stash_current_form(tab) -> None:
    idx = tab.current_index
    if idx is None or idx < 0 or idx >= len(tab.items):
        return
    current = tab.items[idx]
    raw_table_source = str(tab.table_source_id_var.get() or "").strip()
    table_source_id = tab._table_source_display_to_id.get(raw_table_source, raw_table_source)
    updated = OperationBase(
        title=str(tab.title_var.get() or "").strip() or current.title,
        table_source_id=table_source_id,
        service_code=str(tab.service_code_var.get() or "").strip(),
        operation_name=str(tab.operation_name_var.get() or "").strip(),
        main_disease=str(tab.main_disease_var.get() or "").strip(),
        operation_description=tab._get_text(tab.txt_operation_description),
        operation_course=tab._get_text(tab.txt_operation_course),
        medical_devices=tab._get_text(tab.txt_medical_devices),
    )
    tab.items[idx] = updated
    try:
        if current.title != updated.title:
            tab._suspend_select = True
            try:
                tab.lst.delete(idx)
                tab.lst.insert(idx, updated.title)
                tab.lst.selection_set(idx)
                tab.lst.activate(idx)
                tab.lst.see(idx)
            finally:
                tab._suspend_select = False
    except Exception:
        pass


def build_payload(tab) -> OperationBasesPayload:
    default_title = ""
    if tab.current_index is not None and 0 <= tab.current_index < len(tab.items):
        default_title = tab.items[tab.current_index].title
    elif tab.items:
        default_title = tab.items[0].title
    return OperationBasesPayload(default_base=default_title, items=list(tab.items))


def on_form_changed(tab, _event=None) -> None:
    tab._stash_current_form()
    tab.owner.mark_dirty(tab.TAB_ID)


def on_select(tab) -> None:
    if tab._suspend_select:
        return
    tab._stash_current_form()
    tab.current_index = tab._selected_index()
    tab._load_current_to_form()


def load_file(tab) -> None:
    tab._refresh_table_source_options()
    payload = load_operation_bases(tab._bases_path())
    tab.default_base = payload.default_base
    tab.items = list(payload.items or [])
    tab._reload_list()

    if not tab.items:
        tab.current_index = None
        tab._clear_form()
    else:
        target_index = 0
        if tab.default_base:
            for idx, item in enumerate(tab.items):
                if item.title == tab.default_base:
                    target_index = idx
                    break
        tab._select_index(target_index)

    tab.owner.clear_dirty(tab.TAB_ID)
    tab.owner._set_status(f"Базы операции: загружено {len(tab.items)}", ok=True)


def save_file(tab) -> None:
    tab._stash_current_form()
    payload = tab._build_payload()
    try:
        normalized = save_operation_bases(tab._bases_path(), payload)
    except Exception as exc:
        tab.owner._set_status(f"Базы операции: ошибка сохранения: {exc}", ok=False)
        return

    tab.default_base = normalized.default_base
    tab.items = list(normalized.items or [])
    tab._reload_list()
    if tab.items:
        selected = 0
        for idx, item in enumerate(tab.items):
            if item.title == tab.default_base:
                selected = idx
                break
        tab._select_index(selected)
    else:
        tab.current_index = None
        tab._clear_form()
    tab.owner.clear_dirty(tab.TAB_ID)
    tab.owner._set_status("Базы операции: файл сохранён.", ok=True)


def add_base(tab) -> None:
    tab._stash_current_form()
    used = {item.title for item in tab.items}
    base = "Новая база"
    title = base
    index = 1
    while title in used:
        index += 1
        title = f"{base} {index}"
    tab.items.append(
        OperationBase(
            title=title,
            table_source_id="",
            service_code="",
            operation_name="",
            main_disease="",
            operation_description="",
            operation_course="",
            medical_devices="",
        )
    )
    tab._reload_list()
    tab._select_index(len(tab.items) - 1)
    tab.owner.mark_dirty(tab.TAB_ID)
    tab.owner._set_status(f"Добавлена база: {title}", ok=True)


def delete_base(tab) -> None:
    idx = tab._selected_index()
    if idx is None:
        return
    removed = tab.items[idx].title
    tab.items.pop(idx)
    tab._reload_list()
    if tab.items:
        tab._select_index(min(idx, len(tab.items) - 1))
    else:
        tab.current_index = None
        tab._clear_form()
    tab.owner.mark_dirty(tab.TAB_ID)
    tab.owner._set_status(f"Удалена база: {removed}", ok=True)

import tkinter as tk
from tkinter import ttk
from typing import List, Optional

from endohelper.core.services.operation_service import OperationBase
from endohelper.ui.editors.operation_bases_tab_state import (
    add_base,
    build_payload,
    clear_form,
    delete_base,
    get_text,
    load_current_to_form,
    load_file,
    on_form_changed,
    on_select,
    reload_list,
    save_file,
    select_index,
    selected_index,
    set_text,
    stash_current_form,
)
from endohelper.ui.editors.operation_bases_tab_view import build_operation_bases_tab_ui


class OperationBasesTab:
    TAB_ID = "Базы операции"

    def __init__(self, owner):
        self.owner = owner
        self.frame = ttk.Frame(owner.nb)
        owner.nb.add(self.frame, text=self.TAB_ID)

        self.items: List[OperationBase] = []
        self.default_base: str = ""
        self.current_index: Optional[int] = None
        self._suspend_select = False

        self.title_var = tk.StringVar(value="")
        self.table_source_id_var = tk.StringVar(value="")
        self.service_code_var = tk.StringVar(value="")
        self.operation_name_var = tk.StringVar(value="")
        self.main_disease_var = tk.StringVar(value="")
        self._table_source_display_to_id = {}
        self._table_source_id_to_display = {}

        build_operation_bases_tab_ui(self)
        self._bind_events()
        self.load_file()

    def _bind_events(self) -> None:
        for widget in (
            self.ent_title,
            self.ent_service_code,
            self.ent_operation_name,
            self.ent_main_disease,
        ):
            widget.bind("<KeyRelease>", self._on_form_changed)
        self.cmb_table_source.bind("<<ComboboxSelected>>", self._on_form_changed)
        self.txt_operation_description.bind("<KeyRelease>", self._on_form_changed)
        self.txt_operation_course.bind("<KeyRelease>", self._on_form_changed)
        self.txt_medical_devices.bind("<KeyRelease>", self._on_form_changed)

    def _refresh_table_source_options(self) -> None:
        getter = getattr(self.owner, "get_operation_table_source_options", None)
        options = getter() if callable(getter) else []
        if not isinstance(options, list):
            options = []

        display_to_id = {}
        id_to_display = {}
        values = []
        for row in options:
            if not isinstance(row, dict):
                continue
            source_id = str(row.get("id", "") or "").strip()
            title = str(row.get("title", "") or "").strip()
            if not source_id:
                continue
            display = title or source_id
            if display in display_to_id:
                display = f"{display} [{source_id}]"
            display_to_id[display] = source_id
            id_to_display[source_id] = display
            values.append(display)
        get_default = getattr(getattr(self.owner, "master", None), "_get_operation_default_table_source_id", None)
        default_id = str(get_default() or "").casefold() if callable(get_default) else ""
        default = next((name for key, name in id_to_display.items() if key.casefold() == default_id), "")
        default_label = f"По умолчанию — {default}" if default else "По умолчанию"
        display_to_id[default_label] = ""
        id_to_display[""] = default_label
        values.insert(0, default_label)
        self._table_source_display_to_id = display_to_id
        self._table_source_id_to_display = id_to_display
        try:
            self.cmb_table_source.configure(values=values)
        except Exception:
            pass

    def _bases_path(self) -> str:
        return self.owner._path("operation_bases.json")

    def _set_text(self, widget: tk.Text, value: str) -> None:
        set_text(self, widget, value)

    def _get_text(self, widget: tk.Text) -> str:
        return get_text(self, widget)

    def _selected_index(self) -> Optional[int]:
        return selected_index(self)

    def _select_index(self, idx: int) -> None:
        select_index(self, idx)

    def _reload_list(self) -> None:
        reload_list(self)

    def _clear_form(self) -> None:
        clear_form(self)

    def _load_current_to_form(self) -> None:
        load_current_to_form(self)

    def _stash_current_form(self) -> None:
        stash_current_form(self)

    def _build_payload(self):
        return build_payload(self)

    def _on_form_changed(self, _event=None) -> None:
        on_form_changed(self, _event=_event)

    def on_select(self) -> None:
        on_select(self)

    def load_file(self) -> None:
        load_file(self)

    def save_file(self) -> None:
        save_file(self)

    def add_base(self) -> None:
        add_base(self)

    def delete_base(self) -> None:
        delete_base(self)

import tkinter as tk
from tkinter import ttk
from typing import List, Optional

from endohelper.ui.editors.constants import MODULE_FILES, TAB_MODULES_ID
from endohelper.ui.editors.modules_tab_helpers import (
    build_patch_label,
    rebuild_modules_dict_by_order,
    resolve_existing_module_path,
    resolve_file_options,
    selected_option_filename,
    selected_option_label,
    selected_section,
)
from endohelper.ui.editors.modules_tab_state import (
    add_patch,
    add_module,
    clear_form,
    delete_module,
    delete_patch,
    load_patch_to_form,
    move_selected_module,
    on_module_file_selected,
    on_patch_form_changed,
    on_patch_select,
    on_select,
    reload_current,
    save_current,
    select_modules_list_index,
    selected_key,
    set_available_vars,
    stash_current_draft,
    sync_patch_form_state,
    sync_modules_list,
    sync_patches_list,
    update_current_patch_from_form,
)
from endohelper.ui.editors.modules_tab_storage import load_modules_file, save_modules_file
from endohelper.ui.editors.modules_tab_texts import UI_MODULES_TAB
from endohelper.ui.editors.modules_tab_view import build_modules_tab_ui
from endohelper.ui.editors.tab_common import index_for_key


class ModulesTab:
    TAB_ID = TAB_MODULES_ID
    VALUE_TEXT_MIN_WIDTH = 320
    VALUE_TEXT_MIN_HEIGHT = 140
    _UI = UI_MODULES_TAB

    def __init__(self, owner):
        self.owner = owner

        self._mod_options = self._resolve_file_options()
        default_option = self._mod_options[0][0] if self._mod_options else "esophagus_modules.json"
        self._default_filename = self._mod_options[0][1] if self._mod_options else MODULE_FILES[0]

        self.mod_file_var = tk.StringVar(value=default_option)
        self.mod_items_order: List[str] = []
        self.mod_data: dict = {"modules": {}}

        self.current_key: Optional[str] = None
        self.patches: List[dict] = []
        self.current_patch_index: Optional[int] = None
        self._draft_by_key: dict = {}
        self._suspend_patch_select = False
        self._suspend_patch_update = False

        self.available_vars: List[str] = []

        self.frame = ttk.Frame(owner.nb)
        owner.nb.add(self.frame, text=self._UI["tab_title"])

        self._build()
        self.load_file()

        for w in (self.ent_name, self.ent_concl):
            w.bind("<KeyRelease>", lambda _e: self.owner.mark_dirty(self.TAB_ID))
        self.cmb_field.bind("<<ComboboxSelected>>", self._on_patch_form_changed)
        self.cmb_field.bind("<KeyRelease>", self._on_patch_form_changed)
        self.txt_value.bind("<KeyRelease>", self._on_patch_form_changed)
        self.op_var.trace_add("write", self._on_patch_form_changed)

    def _resolve_file_options(self):
        getter = getattr(self.owner, "get_module_file_options", None)
        if callable(getter):
            try:
                return resolve_file_options(getter() or [], MODULE_FILES)
            except Exception:
                pass
        return resolve_file_options([], MODULE_FILES)

    def _selected_filename(self) -> str:
        return selected_option_filename(
            selected_value=str(self.mod_file_var.get() or ""),
            options=self._mod_options,
            default_filename=self._default_filename,
        )

    def _selected_label(self) -> str:
        return selected_option_label(
            selected_value=str(self.mod_file_var.get() or ""),
            options=self._mod_options,
        )

    def get_selected_section(self) -> str:
        filename = self._selected_filename()
        section_module_files = getattr(self.owner, "section_module_files", {}) or {}
        return selected_section(filename, section_module_files)

    def _build(self):
        build_modules_tab_ui(self, ui=self._UI)

    def _on_module_file_selected(self):
        on_module_file_selected(self)

    def set_available_vars(self, vars_list: List[str]):
        set_available_vars(self, vars_list, ui=self._UI)

    def _resolve_existing_module_path(self, filename: str):
        return resolve_existing_module_path(
            filename=filename,
            path_resolver=self.owner._path,
            section_module_files=getattr(self.owner, "section_module_files", {}) or {},
        )

    def load_file(self):
        load_modules_file(self)

    def save_file(self):
        save_modules_file(self)

    def _selected_key(self) -> Optional[str]:
        return selected_key(self.lst, self.mod_items_order, self.current_key)

    def _index_for_key(self, key: Optional[str]) -> int:
        return index_for_key(self.mod_items_order, key)

    def _select_list_index(self, idx: int) -> None:
        select_modules_list_index(self.lst, self.mod_items_order, idx)

    def _sync_modules_list(self) -> None:
        sync_modules_list(self.lst, self.mod_items_order)

    def _rebuild_modules_dict_by_order(self):
        self.mod_items_order, ordered = rebuild_modules_dict_by_order(
            mod_data=self.mod_data,
            mod_items_order=self.mod_items_order,
        )
        return ordered

    def _stash_current_draft(self) -> None:
        stash_current_draft(self)

    def on_select(self):
        on_select(self)

    def _clear_form(self):
        clear_form(self)

    def _patch_label(self, patch: dict) -> str:
        return build_patch_label(patch)

    def _sync_patch_form_state(self):
        sync_patch_form_state(self)

    def _sync_patches_list(self):
        sync_patches_list(self)

    def _load_patch_to_form(self, patch: dict):
        load_patch_to_form(self, patch)

    def _update_current_patch_from_form(self):
        update_current_patch_from_form(self)

    def _on_patch_form_changed(self, *_):
        on_patch_form_changed(self)

    def on_patch_select(self):
        on_patch_select(self)

    def add_patch(self):
        add_patch(self)

    def delete_patch(self):
        delete_patch(self)

    def reload_current(self):
        reload_current(self)

    def save_current(self, silent: bool = False):
        save_current(self, silent=silent)

    def add_module(self):
        add_module(self)

    def delete_module(self):
        delete_module(self)

    def _move_selected_module(self, offset: int) -> None:
        move_selected_module(self, offset)

    def move_module_up(self) -> None:
        self._move_selected_module(-1)

    def move_module_down(self) -> None:
        self._move_selected_module(1)

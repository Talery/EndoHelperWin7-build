import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional

from endohelper.ui.editors.constants import SECTIONS, TAB_DEFAULTS_ID
from endohelper.ui.editors.defaults_tab_helpers import (
    SECTION_FALLBACK_LABELS,
    resolve_section_options,
    selected_section,
    vars_caption,
)
from endohelper.ui.editors.defaults_tab_edit import handle_defaults_double_click
from endohelper.ui.editors.defaults_tab_state import (
    add_defaults_row,
    delete_defaults_row,
    load_defaults_file,
    refresh_defaults_table,
    save_defaults_file,
    selected_field,
)
from endohelper.ui.editors.defaults_tab_texts import UI_DEFAULTS_TAB
from endohelper.ui.editors.defaults_tab_view import build_defaults_tab_ui


_SECTION_FALLBACK_LABELS = SECTION_FALLBACK_LABELS
_UI = UI_DEFAULTS_TAB


class DefaultsTab:
    TAB_ID = TAB_DEFAULTS_ID

    def __init__(self, owner):
        self.owner = owner
        self._section_options = self._resolve_section_options()
        default_option = self._section_options[0][0] if self._section_options else "esophagus"
        self.section_var = tk.StringVar(value=default_option)
        self._sections = [section for _label, section in self._section_options] or list(SECTIONS)
        self.data: dict = {}
        self._edit_entry = None

        self.available_vars_by_section: Dict[str, List[str]] = {s: [] for s in set(list(SECTIONS) + self._sections)}

        self.frame = ttk.Frame(owner.nb)
        owner.nb.add(self.frame, text=_UI["tab_title"])

        self._build()
        self.load_file()

    def _resolve_section_options(self):
        return resolve_section_options(self.owner)

    def _selected_section(self) -> str:
        return selected_section(self.section_var.get(), self._section_options)

    def _vars_caption(self, vars_list: List[str]) -> str:
        return vars_caption(vars_list, vars_prefix=_UI["vars_prefix"], vars_none=_UI["vars_none"])

    def _build(self):
        build_defaults_tab_ui(self, _UI)

    def set_available_vars(self, vars_by_section: Dict[str, List[str]]):
        self.available_vars_by_section = vars_by_section or {s: [] for s in set(list(SECTIONS) + self._sections)}
        sec = self._selected_section()
        vars_list = self.available_vars_by_section.get(sec, []) or []
        self.vars_label.configure(text=self._vars_caption(vars_list))

    def load_file(self):
        load_defaults_file(self, tab_id=self.TAB_ID, ui=_UI)

    def save_file(self):
        save_defaults_file(self, tab_id=self.TAB_ID, ui=_UI)

    def refresh_table(self):
        refresh_defaults_table(self)

    def _selected_field(self) -> Optional[str]:
        return selected_field(self.tree)

    def add_row(self):
        add_defaults_row(self, tab_id=self.TAB_ID, ui=_UI)

    def delete_row(self):
        delete_defaults_row(self, tab_id=self.TAB_ID, ui=_UI)

    def on_double_click(self, event):
        handle_defaults_double_click(self, event, ui=_UI)

from tkinter import ttk
from typing import Dict

from endohelper.config.replacements_store import REPLACEMENTS_FILE
from endohelper.ui.editors.constants import TAB_REPLACEMENTS_ID
from endohelper.ui.editors.replacements_tab_actions import add_or_update_replacement, delete_selected_replacements
from endohelper.ui.editors.replacements_tab_paths import replacements_file_name, resolve_replacements_path
from endohelper.ui.editors.replacements_tab_state import (
    build_replacements_preview_text,
    collect_replacements_payload,
    load_map_to_tree,
    load_replacements_file,
    save_replacements_file,
    tree_to_map,
)
from endohelper.ui.editors.replacements_tab_texts import REPLACEMENTS_CATEGORY_TITLES, UI_REPLACEMENTS_TAB
from endohelper.ui.editors.replacements_tab_view import build_replacements_tab_ui, make_replacements_tab


_UI = UI_REPLACEMENTS_TAB
_CATEGORY_TITLES = REPLACEMENTS_CATEGORY_TITLES


class ReplacementsTab:
    TAB_ID = TAB_REPLACEMENTS_ID

    def __init__(self, owner, replacements_path: str = ""):
        self.owner = owner
        self.replacements_path = self._resolve_replacements_path(replacements_path)

        self.frame = ttk.Frame(owner.nb)
        owner.nb.add(self.frame, text=_UI["tab_title"])

        self.tab_device = None
        self.tab_doctor = None
        self.tab_nurse = None

        self._build()
        self.load_file()

    @staticmethod
    def _resolve_replacements_path(path: str) -> str:
        return resolve_replacements_path(path, default_path=REPLACEMENTS_FILE)

    def _build(self):
        build_replacements_tab_ui(self, ui=_UI, category_titles=_CATEGORY_TITLES)

    def _make_tab(self, notebook: ttk.Notebook, label: str):
        return make_replacements_tab(self, notebook, label, ui=_UI)

    def _file_name(self) -> str:
        return replacements_file_name(self.replacements_path, fallback_name=REPLACEMENTS_FILE)

    @staticmethod
    def _load_map_to_tree(tree: ttk.Treeview, mapping: Dict[str, str]):
        load_map_to_tree(tree, mapping)

    @staticmethod
    def _tree_to_map(tree: ttk.Treeview) -> Dict[str, str]:
        return tree_to_map(tree)

    def _collect_payload(self):
        return collect_replacements_payload(self)

    def build_preview_text(self) -> str:
        return build_replacements_preview_text(self, category_titles=_CATEGORY_TITLES)

    def load_file(self):
        load_replacements_file(self, ui=_UI)

    def save_file(self):
        save_replacements_file(self, ui=_UI)

    def _add_or_update(self, label: str, tree: ttk.Treeview, ent_from: ttk.Entry, ent_to: ttk.Entry):
        add_or_update_replacement(self, label, tree, ent_from, ent_to, ui=_UI)

    def _delete_selected(self, label: str, tree: ttk.Treeview):
        delete_selected_replacements(self, label, tree, ui=_UI)

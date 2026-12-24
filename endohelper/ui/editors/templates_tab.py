import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional, Tuple

from endohelper.ui.editors import templates_tab_runtime as runtime
from endohelper.ui.editors.constants import TEMPLATE_FILES, TAB_TEMPLATES_ID
from endohelper.ui.editors.tab_common import index_for_key, select_list_index, selected_list_key
from endohelper.ui.editors.templates_tab_state import (
    add_variant,
    delete_variant,
    format_txt,
    load_file,
    on_select,
    reload_current,
    save_current,
    save_file,
    stash_current_draft,
)
from endohelper.ui.editors.templates_tab_view import build_templates_tab_ui


class TemplatesTab:
    TAB_ID = TAB_TEMPLATES_ID
    BODY_TEXT_MIN_WIDTH = 360
    BODY_TEXT_MIN_HEIGHT = 170

    def __init__(self, owner):
        self.owner = owner

        self._tpl_options = self._resolve_file_options()
        default_option = self._tpl_options[0][0] if self._tpl_options else "esophagus.txt"
        self._default_filename = self._tpl_options[0][1] if self._tpl_options else TEMPLATE_FILES[0]

        self.tpl_file_var = tk.StringVar(value=default_option)
        self.include_in_conclusion_var = tk.BooleanVar(value=False)
        self.default_base_var = tk.BooleanVar(value=False)
        self.tpl_items_order: List[str] = []
        self.tpl_variants: Dict[str, str] = {}
        self.conclusion_aliases_by_section: Dict[str, Dict[str, str]] = {}
        self.base_defaults_by_section: Dict[str, str] = {}
        self._draft_title_by_key: Dict[str, str] = {}
        self.current_key: Optional[str] = None

        self.frame = ttk.Frame(owner.nb)
        owner.nb.add(self.frame, text="Шаблоны (txt)")

        self._build()
        self.load_file()

        self.ent_title.bind("<KeyRelease>", lambda e: self.owner.mark_dirty(self.TAB_ID))
        self.txt_body.bind("<KeyRelease>", lambda e: self.owner.mark_dirty(self.TAB_ID))

    def _resolve_file_options(self) -> List[Tuple[str, str]]:
        return runtime.resolve_tab_file_options(self)

    def _selected_filename(self) -> str:
        return runtime.selected_tab_filename(self)

    def _selected_label(self) -> str:
        return runtime.selected_tab_label(self)

    def _conclusion_aliases_path(self) -> str:
        return runtime.conclusion_aliases_path(self)

    def _defaults_path(self) -> str:
        return runtime.defaults_path(self)

    def _normalize_base_defaults(self, data) -> Dict[str, str]:
        return runtime.normalize_base_defaults(data)

    def _read_json(self, path: str):
        return runtime.read_json_file(path)

    def _write_json(self, path: str, payload) -> None:
        runtime.write_json_file(path, payload)

    def _write_text(self, path: str, text: str) -> None:
        runtime.write_text_file(path, text)

    @staticmethod
    def _load_template_variants(path: str) -> Dict[str, str]:
        return runtime.load_template_variants_file(path)

    def _load_base_defaults(self) -> Dict[str, str]:
        return runtime.load_base_defaults(self)

    def _persist_base_defaults(self) -> None:
        runtime.persist_base_defaults(self)

    def _fallback_default_key(self, section: str) -> str:
        return runtime.fallback_default_variant_key(self, section)

    def _is_variant_default_base(self, section: str, key: str) -> bool:
        return runtime.variant_is_default_base(self, section, key)

    def _set_variant_default_base(self, section: str, key: str, enabled: bool) -> None:
        runtime.set_default_base_variant(self, section, key, enabled)

    def _rename_base_default_variant(self, section: str, old_key: str, new_key: str) -> None:
        runtime.rename_default_base_variant(self, section, old_key, new_key)

    def _drop_base_default_variant(self, section: str, key: str) -> None:
        runtime.drop_default_base_variant(self, section, key)

    def _default_base_checked(self) -> bool:
        return runtime.default_base_checked(self)

    def _normalize_conclusion_aliases(self, data) -> Dict[str, Dict[str, str]]:
        return runtime.normalize_conclusion_aliases(data)

    def _selected_section(self) -> str:
        return runtime.selected_tab_section(self)

    def _is_variant_included_in_conclusion(self, section: str, key: str) -> bool:
        return runtime.variant_included_in_conclusion(self, section, key)

    def _set_variant_included_in_conclusion(self, section: str, key: str, enabled: bool) -> None:
        runtime.set_conclusion_variant(self, section, key, enabled)

    def _rename_conclusion_variant(self, section: str, old_key: str, new_key: str) -> None:
        runtime.rename_conclusion_variant_key(self, section, old_key, new_key)

    def _build(self):
        build_templates_tab_ui(self)

    def _resolve_existing_template_path(self, filename: str) -> Tuple[str, str]:
        return runtime.resolve_existing_path_for_tab(self, filename)

    def get_raw_file_text(self, filename: str) -> str:
        return runtime.raw_file_text(self, filename)

    def load_file(self):
        load_file(self)

    def _format_txt(self) -> str:
        return format_txt(self)

    def save_file(self):
        save_file(self)

    def _selected_key(self) -> Optional[str]:
        return selected_list_key(self.lst, self.tpl_items_order, self.current_key)

    def _index_for_key(self, key: Optional[str]) -> int:
        return index_for_key(self.tpl_items_order, key)

    def _select_list_index(self, idx: int) -> None:
        select_list_index(self.lst, self.tpl_items_order, idx)

    def _stash_current_draft(self) -> None:
        stash_current_draft(self)

    def on_select(self):
        on_select(self)

    def reload_current(self):
        reload_current(self)

    def save_current(self, silent: bool = False):
        save_current(self, silent=silent)

    def add_variant(self):
        add_variant(self)

    def delete_variant(self):
        delete_variant(self)

import os
import tkinter as tk
from tkinter import ttk
from typing import Dict, List

from endohelper.core.services.profile_service import iter_profiles, normalize_profile_id
from endohelper.core.services.hotkeys_service import (
    HOTKEY_ACTION_OPEN_SNAPSHOTS,
    HOTKEY_ACTION_REFRESH_HINTS,
    HOTKEY_ACTION_SAVE_ALL,
    HOTKEY_ACTION_SAVE_TAB,
    format_hotkey_for_ui,
    normalize_hotkeys_map,
)
from endohelper.core.services.protocol_service import load_template_variants
from endohelper.ui.editors.base import EditorBaseWindow
from endohelper.ui.editors.constants import (
    DEFAULT_SECTION_TEMPLATE_FILE,
    defaults_section_options,
    module_file_options,
    section_for_template_file,
    section_title,
    template_file_options,
    template_files_for_sections,
)
from endohelper.ui.editors.defaults_tab import DefaultsTab
from endohelper.ui.editors.modules_tab import ModulesTab
from endohelper.ui.editors.preview import render_preview_text
from endohelper.ui.editors.replacements_tab import ReplacementsTab
from endohelper.ui.editors.templates_tab import TemplatesTab
from endohelper.ui.editors.operation_bases_tab import OperationBasesTab
from endohelper.ui.editors.vars_scanner import scan_vars_from_templates
from endohelper.ui.protocol_editor_hints import ProtocolEditorHintsMixin
from endohelper.ui.protocol_editor_hotkeys import ProtocolEditorHotkeysMixin
from endohelper.ui.protocol_editor_preview import ProtocolEditorPreviewMixin
from endohelper.ui.protocol_editor_snapshots import ProtocolEditorSnapshotsMixin
from endohelper.ui.protocol_editor_profile import ProtocolEditorProfileMixin


class ProtocolEditorWindow(
    ProtocolEditorPreviewMixin,
    ProtocolEditorHintsMixin,
    ProtocolEditorHotkeysMixin,
    ProtocolEditorProfileMixin,
    ProtocolEditorSnapshotsMixin,
    EditorBaseWindow,
):
    """
    Toolbar + hotkeys + vars scanner + live preview.
    """

    def __init__(self, master, texts_dir: str, on_saved=None, log=None, hotkeys_map=None):
        super().__init__(master, texts_dir=texts_dir, on_saved=on_saved, log=log)

        self.profile_items = self._resolve_profile_items(master)
        self.profile_label_to_id = {label: profile_id for label, profile_id in self.profile_items}
        self.profile_id_to_label = {profile_id: label for label, profile_id in self.profile_items}
        self.profile_var = tk.StringVar(value="")

        self.section_titles = self._resolve_section_titles(master)
        self.visible_sections = self._resolve_visible_sections(master)
        self.section_template_files = self._resolve_section_template_files(master)
        self.section_module_files = self._resolve_section_module_files(master)
        self.replacements_path = self._resolve_replacements_path(master)
        self.mode_kind = self._resolve_mode_kind(master)
        self.hotkeys_map = self._resolve_hotkeys_map(master, hotkeys_map)

        self._vars_by_section = {}
        self._bound_hotkeys = []
        self._hotkeys_hint_var = tk.StringVar(value="")

        self._snapshots: List[dict] = []
        self._snapshot_limit = 25

        self._build_toolbar()
        self._sync_profile_selector_from_master(master)

        self.exam_tab = None
        self.templates_tab = None
        self.modules_tab = None
        self.defaults_tab = None
        self.operation_bases_tab = None
        self.replacements_tab = None

        if self.mode_kind == "operation":
            self.operation_bases_tab = OperationBasesTab(self)
            self.replacements_tab = ReplacementsTab(self, replacements_path=self.replacements_path)
            self._tabs = [self.operation_bases_tab, self.replacements_tab]
        else:
            self.templates_tab = TemplatesTab(self)
            if self._compact_dialog:
                from endohelper.ui.editors.exam_tab import ExamTab

                self.exam_tab = ExamTab(self)
            self.modules_tab = ModulesTab(self)
            self.defaults_tab = DefaultsTab(self)
            self.replacements_tab = ReplacementsTab(self, replacements_path=self.replacements_path)
            self._tabs = [self.templates_tab, self.modules_tab, self.defaults_tab, self.replacements_tab]
            if self.exam_tab:
                self._tabs.insert(1, self.exam_tab)
            self.refresh_variable_hints()
        if self._compact_dialog:
            names = (["Базы операций", "Замены"] if self.mode_kind == "operation" else
                     ["Основной текст", "Параметры исследования", "Находки", "Значения по умолчанию", "Замены"])
            for index, name in enumerate(names):
                self.nb.tab(index, text=name)
            if self.exam_tab:
                self._toggle_advanced_tabs()
                self.nb.bind("<<NotebookTabChanged>>", self._sync_exam_tab, add="+")
        self._bind_hotkeys()
        self.bind("<Destroy>", lambda _e: self._unbind_hotkeys(), add=True)
        self.nb.bind("<<NotebookTabChanged>>", lambda *_: self.schedule_preview_refresh(), add=True)
        self.schedule_preview_refresh(delay_ms=0)

    def _toggle_advanced_tabs(self) -> None:
        for tab in (self.defaults_tab, self.replacements_tab):
            if self.nb.tab(tab.frame, "state") == "hidden":
                self.nb.add(tab.frame)
            else:
                self.nb.hide(tab.frame)

    def _sync_exam_tab(self, _event) -> None:
        active = self.nb.select() == str(self.exam_tab.frame)
        if active:
            self.exam_tab.refresh()
        self.save_button.configure(state="disabled" if active else "normal")

    def get_template_file_options(self):
        return template_file_options(
            self.section_titles,
            self.visible_sections,
            self.section_template_files,
        )

    def get_module_file_options(self):
        return module_file_options(
            self.section_titles,
            self.visible_sections,
            self.section_module_files,
        )

    def get_defaults_section_options(self):
        return defaults_section_options(self.section_titles, self.visible_sections)

    def get_template_files(self):
        return template_files_for_sections(
            self.visible_sections,
            self.section_template_files,
        )

    def get_section_title(self, section: str) -> str:
        return section_title(section, self.section_titles)

    def get_operation_table_source_options(self):
        master = getattr(self, "master", None)
        get_sources = getattr(master, "_get_operation_table_sources", None)
        if not callable(get_sources):
            return []
        try:
            values = list(get_sources() or [])
        except Exception:
            return []
        out = []
        for item in values:
            if not isinstance(item, dict):
                continue
            source_id = str(item.get("id", "") or "").strip()
            title = str(item.get("title", "") or "").strip()
            if not source_id:
                continue
            filename = os.path.basename(str(item.get("excel_path") or "").strip())
            label = f"{title or source_id} — {filename or 'файл не выбран'}"
            out.append({"id": source_id, "title": label})
        return out

    # ---------- toolbar ----------
    def _build_toolbar(self):
        if getattr(self, "_compact_dialog", False):
            from endohelper.ui.compact_dialogs import editor_toolbar

            return editor_toolbar(self)
        bar = self.toolbar_frame

        if self.profile_items:
            ttk.Label(bar, text="Профиль:").pack(side="left", padx=(0, 6))
            profile_combo = ttk.Combobox(
                bar,
                textvariable=self.profile_var,
                state="readonly",
                values=[label for label, _profile_id in self.profile_items],
                width=16,
            )
            profile_combo.pack(side="left", padx=(0, 10))
            profile_combo.bind("<<ComboboxSelected>>", lambda _e: self._on_profile_selected())

        ttk.Button(bar, text="Сохранить вкладку", command=self._save_current_tab).pack(side="left")
        ttk.Button(bar, text="Снимок", command=self._create_snapshot_manual).pack(side="left", padx=(8, 0))

        more = ttk.Menubutton(bar, text="Ещё")
        menu = tk.Menu(more, tearoff=0)
        menu.add_command(label="Сохранить всё", command=self.save_all)
        menu.add_command(label="Обновить подсказки", command=self.refresh_variable_hints)
        menu.add_separator()
        menu.add_command(label="История снимков…", command=self._open_snapshots_window)
        more.configure(menu=menu)
        more.pack(side="left", padx=(8, 0))

        self._update_hotkeys_hint()
        ttk.Label(bar, textvariable=self._hotkeys_hint_var, foreground="#666").pack(side="right")

    def _save_current_tab(self):
        try:
            idx = self.nb.index("current")
        except Exception:
            return

        try:
            tab = self._tabs[idx]
        except Exception:
            return

        if tab is getattr(self, "exam_tab", None):
            return
        try:
            if getattr(self, "_compact_dialog", False):
                from endohelper.ui.editors.compact_tabs import commit_form

                if not commit_form(tab):
                    return
            self._last_status_ok = True
            tab.save_file()
            if not self._last_status_ok:
                return
            self._set_status("Текущая вкладка сохранена.", ok=True)
            self._notify_saved()
            self.schedule_preview_refresh()
        except Exception as e:
            self._set_status(f"Не удалось сохранить вкладку: {e}", ok=False)

    def save_all(self):
        if getattr(self, "_compact_dialog", False):
            from endohelper.ui.editors.compact_tabs import commit_form

            for tab in self._tabs:
                if not commit_form(tab):
                    self.nb.select(tab.frame)
                    return
        self._push_snapshot("Перед 'Сохранить всё'")
        super().save_all()


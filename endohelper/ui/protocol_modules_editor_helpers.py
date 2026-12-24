from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import List, Optional

from endohelper.core.protocol_modules import module_is_insert
from endohelper.core.services.protocol_service import (
    extract_selected_module_names,
    module_label,
    update_module_params,
)


class ProtocolModulesEditorHelpersMixin:
    def _clear_frame(self, frame):
        if not frame:
            return
        for w in frame.winfo_children():
            try:
                w.destroy()
            except Exception:
                pass

    def _modules_container_for_section(self, section: str):
        return {
            "esophagus": getattr(self, "sec_esophagus_modules", None),
            "stomach": getattr(self, "sec_stomach_modules", None),
            "duodenum": getattr(self, "sec_duodenum_modules", None),
        }.get(section)

    def _set_modules_block_visibility(self, section: str, visible: bool) -> None:
        container = self._modules_container_for_section(section)
        if container is None:
            return

        try:
            is_visible = bool(container.winfo_manager())
        except Exception:
            is_visible = False

        if visible:
            if is_visible:
                return
            pack_kwargs = {"fill": "x", "padx": 6, "pady": (0, 6)}
            before_widget = getattr(container, "_pack_before", None)
            if before_widget is not None:
                pack_kwargs["before"] = before_widget
            try:
                container.pack(**pack_kwargs)
            except Exception:
                try:
                    container.pack(fill="x", padx=6, pady=(0, 6))
                except Exception:
                    pass
            return

        if not is_visible:
            return
        try:
            container.pack_forget()
        except Exception:
            pass

    def _selected_modules_list(self, section: str) -> List[str]:
        varmap = self.modules_vars.get(section, {})
        flags = {}
        for name, v in varmap.items():
            try:
                flags[name] = bool(v.get())
            except Exception:
                pass
        return extract_selected_module_names(flags)

    def _regular_module_column_index(self, regular_index: int) -> int:
        try:
            per_col = int(getattr(self, "REGULAR_MODULES_PER_COLUMN", 4) or 4)
        except Exception:
            per_col = 4
        per_col = max(1, per_col)
        try:
            idx = int(regular_index)
        except Exception:
            idx = 0
        return max(0, idx // per_col)

    def _update_module_checkbox_label(self, cb: ttk.Checkbutton, name: str):
        cb.configure(text=module_label(name))

    def _on_module_param_changed(
        self,
        section: str,
        name: str,
        param_key: str,
        var: tk.StringVar,
        cb: Optional[ttk.Checkbutton],
    ):
        val = (var.get() or "").strip()
        self.module_params = update_module_params(self.module_params, section, name, param_key, val)
        if cb is not None:
            self._update_module_checkbox_label(cb, name)

        try:
            if self.modules_vars.get(section, {}).get(name, None) and self.modules_vars[section][name].get():
                section_manual = False
                is_section_manual = getattr(self, "protocol_is_section_manual_override", None)
                if callable(is_section_manual):
                    try:
                        section_manual = bool(is_section_manual(section))
                    except Exception:
                        section_manual = False

                conclusion_manual = False
                is_conclusion_manual = getattr(self, "protocol_is_conclusion_manual_override", None)
                if callable(is_conclusion_manual):
                    try:
                        conclusion_manual = bool(is_conclusion_manual())
                    except Exception:
                        conclusion_manual = False

                if section_manual or conclusion_manual:
                    self.on_modules_changed(section)
                else:
                    self.rebuild_section_text(section)
                return
        except Exception:
            pass
        try:
            insert_applied = getattr(self, "insert_modules_applied", {}) or {}
            if name in (insert_applied.get(section, []) or []):
                controller_getter = getattr(self, "_get_protocol_controller", None)
                if callable(controller_getter):
                    try:
                        controller_getter().on_conclusion_inputs_changed()
                        return
                    except Exception:
                        pass
                self.rebuild_conclusion()
        except Exception:
            pass

    def _sync_module_param_visibility(self, section: str):
        compact = getattr(self, "_compact", None)
        if compact is not None:
            compact.reflow()
            return
        entries = self.module_param_entries.get(section, {}) or {}
        for name, ent in entries.items():
            is_insert_module = False
            try:
                defs = {
                    "esophagus": self.esophagus_modules,
                    "stomach": self.stomach_modules,
                    "duodenum": self.duodenum_modules,
                }.get(section, {}) or {}
                is_insert_module = module_is_insert(defs.get(name))
            except Exception:
                is_insert_module = False
            try:
                checked = bool(self.modules_vars.get(section, {}).get(name, None) and self.modules_vars[section][name].get())
            except Exception:
                checked = False
            try:
                if checked or is_insert_module:
                    if not ent.winfo_manager():
                        ent.pack(side="left", padx=(6, 0))
                else:
                    if ent.winfo_manager():
                        ent.pack_forget()
            except Exception:
                pass

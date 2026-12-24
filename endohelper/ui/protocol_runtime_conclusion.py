from __future__ import annotations

import importlib
import sys
from typing import Dict, List

from endohelper.core.protocol_texts import DEFAULT_CONCLUSION_IF_ALL_NORMAL
from endohelper.core.services.conclusion_order_service import sanitize_priority_map
from endohelper.core.finding_forms import FindingModule, render_rows
from endohelper.ui.protocol_runtime_manual import ProtocolRuntimeManualMixin


def _protocol_runtime_module():
    module_name = "endohelper.ui.protocol_runtime"
    module = sys.modules.get(module_name)
    if module is None:
        module = importlib.import_module(module_name)
    return module


class ProtocolRuntimeConclusionMixin(ProtocolRuntimeManualMixin):
    def _selected_modules_by_section(self) -> Dict[str, List[str]]:
        out: Dict[str, List[str]] = {}
        insert_applied = getattr(self, "insert_modules_applied", {}) or {}
        for section in self._sections():
            merged: List[str] = []
            for name in self._selected_modules_list(section):
                if name not in merged:
                    merged.append(name)
            for name in (insert_applied.get(section, []) or []):
                if name not in merged:
                    merged.append(name)
            out[section] = merged
        return out

    def _save_settings_prefer_debounced(self) -> None:
        # Use debounced persistence when host app provides it; fallback to immediate save.
        queue_save = getattr(self, "queue_settings_save", None)
        if callable(queue_save):
            queue_save()
            return
        self.save_settings()

    def _conclusion_priority_map(self) -> Dict[str, int]:
        value = getattr(self, "conclusion_item_priority", {})
        cleaned = sanitize_priority_map(value)
        try:
            self.conclusion_item_priority = cleaned
        except Exception:
            pass
        return cleaned

    def protocol_selected_modules_list(self, section: str) -> List[str]:
        return self._selected_modules_list(section)

    def protocol_set_selected_modules(self, section: str, values: List[str]) -> None:
        self.selected_modules[section] = list(values or [])

    def protocol_save_settings_prefer_debounced(self) -> None:
        self._save_settings_prefer_debounced()

    def protocol_sync_module_param_visibility(self, section: str) -> None:
        self._sync_module_param_visibility(section)

    def protocol_schedule_conclusion_rebuild(self) -> None:
        self._debounced_rebuild_conclusion()

    def protocol_can_rebuild_conclusion(self) -> bool:
        is_operation_mode = getattr(self, "_is_operation_mode", None)
        if callable(is_operation_mode):
            try:
                if bool(is_operation_mode()):
                    return False
            except Exception:
                pass
        if not self.txt_conclusion:
            return False
        if not self.auto_conclusion_var.get():
            return False
        if self.protocol_is_conclusion_manual_override():
            return False
        return True

    def protocol_build_conclusion_text(self) -> str:
        selected_modules = self._selected_modules_by_section()
        mod = _protocol_runtime_module()
        compact = getattr(self, "_compact", None)
        incomplete = compact and "__incomplete__" in self.module_params.get("duodenum", {}).get("__exam__", {})
        result = mod.build_protocol_conclusion_text(
            active_profile_id=str(getattr(self, "active_profile_id", "") or ""),
            visible_sections=self._sections(),
            section_choices={
                "esophagus": self.esophagus_choice.get(),
                "stomach": self.stomach_choice.get(),
                "duodenum": "" if incomplete else self.duodenum_choice.get(),
            },
            selected_modules_by_section=selected_modules,
            modules_by_section=self.modules_by_section_tuple(),
            module_params_by_section=self.module_params,
            conclusion_aliases_by_section=self.conclusion_aliases_by_section,
            conclusion_priority=self._conclusion_priority_map(),
        )
        if not compact:
            return result
        parts = []
        for section, names in selected_modules.items():
            section_params = self.module_params.get(section, {})
            if section_params.get("__exam__"):
                from endohelper.core.exam_parameters import active_parameters, render_parameter

                forms = self.exam_parameters.get(section, {})
                for form, values in active_parameters(forms, section_params):
                    _, conclusion = render_parameter(form, values)
                    if conclusion:
                        parts.append(conclusion)
                if (parts or incomplete) and result == DEFAULT_CONCLUSION_IF_ALL_NORMAL:
                    result = ""
            if section_params.get("__classifications__"):
                from endohelper.core.classifications import active_classifications, render_classification

                forms = getattr(self, "classifications", {}).get(section, {})
                for form, values in active_classifications(forms, section_params):
                    _, conclusion = render_classification(form, values)
                    if conclusion:
                        parts.append(conclusion)
                if parts and result == DEFAULT_CONCLUSION_IF_ALL_NORMAL:
                    result = ""
            definitions = getattr(self, section + "_modules")
            for name in names:
                module = definitions.get(name)
                if isinstance(module, FindingModule):
                    params = self.module_params.get(section, {}).get(name, {})
                    _, conclusion = render_rows(module.form, params)
                    if result == DEFAULT_CONCLUSION_IF_ALL_NORMAL:
                        result = ""
                    if conclusion:
                        parts.append(conclusion)
        return " ".join(filter(None, [result] + parts))

    def protocol_set_conclusion_text(self, value: str) -> None:
        if not self.txt_conclusion:
            return
        self._set_text(self.txt_conclusion, value)

    def protocol_get_conclusion_text(self) -> str:
        return self._get_text(self.txt_conclusion) if self.txt_conclusion else ""

    def protocol_get_operation_course_text(self) -> str:
        txt = getattr(self, "txt_operation_course", None)
        return self._get_text(txt) if txt else ""

    def protocol_get_operation_medical_devices_text(self) -> str:
        txt = getattr(self, "txt_operation_medical_devices", None)
        return self._get_text(txt) if txt else ""

    def on_modules_changed(self, section: str):
        self._get_protocol_controller().on_modules_changed(section)

    def on_text_edited(self, section: str = "", is_conclusion: bool = False):
        self._get_protocol_controller().on_text_edited(section=section, is_conclusion=is_conclusion)

    def _debounced_rebuild_conclusion(self, delay_ms: int = 250):
        try:
            if self._conclusion_job:
                self.after_cancel(self._conclusion_job)
        except Exception:
            pass
        try:
            self._conclusion_job = self.after(delay_ms, self._run_rebuild_conclusion)
        except Exception:
            self.rebuild_conclusion()

    def _run_rebuild_conclusion(self):
        self._conclusion_job = None
        self.rebuild_conclusion()

    def rebuild_conclusion(self):
        self._get_protocol_controller().rebuild_conclusion()

    def refresh_conclusion_on_demand(self):
        self._get_protocol_controller().refresh_conclusion_on_demand()

    def collect_protocol_texts(self):
        return self._get_protocol_controller().collect_protocol_texts()

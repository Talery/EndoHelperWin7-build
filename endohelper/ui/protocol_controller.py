from __future__ import annotations

import logging
from typing import Dict, Optional

from endohelper.ui.app_context import AppContext
from endohelper.ui.protocol_controller_findings import ProtocolControllerFindingsMixin

LOGGER = logging.getLogger(__name__)


class ProtocolController(ProtocolControllerFindingsMixin):
    _PAIR_MARKER_PREFIX = "__PAIR__"
    _CHUNK_MARKER_PREFIX = "__CHUNK__"

    def __init__(self, app: AppContext):
        self._app = app

    def log_action(self, action: str, section: Optional[str] = None) -> None:
        sec = str(section or "").strip() or "-"
        LOGGER.info("[protocol_controller] action=%s section=%s", action, sec)

    def load_text_variants(self) -> None:
        self.log_action("load_text_variants")
        self._app.protocol_load_text_variants()

    def reset_protocol_defaults(self) -> None:
        self.log_action("reset_protocol_defaults")
        self._app.protocol_reset_defaults()

    def reset_section_defaults(self, section: str) -> None:
        self.log_action("reset_section_defaults", section)
        self._app.protocol_reset_section_defaults(section)

    def rebuild_section_text(self, section: str, update_conclusion: bool = True) -> None:
        self.log_action("rebuild_section_text", section)
        self._app.protocol_rebuild_section_text(section, update_conclusion=update_conclusion)

    def on_variant_selected(self, section: str) -> None:
        self.log_action("variant_selected", section)
        self._app.protocol_clear_section_manual_override(section)
        self._app.protocol_rebuild_section_text(section, update_conclusion=True)

    def on_modules_changed(self, section: str) -> None:
        self.log_action("modules_changed", section)
        selected = self._app.protocol_selected_modules_list(section)
        self._app.protocol_set_selected_modules(section, selected)
        self._app.protocol_save_settings_prefer_debounced()
        self._app.protocol_sync_module_param_visibility(section)
        manual_conclusion = self._is_conclusion_manual_override()
        if self._app.protocol_is_section_manual_override(section):
            self._sync_manual_section_text_with_findings(section=section, selected_modules=selected)
            self._schedule_or_sync_conclusion_after_findings()
            return
        self._set_section_auto_findings(section, [])
        self._set_section_auto_suffix(section, "")
        self._app.protocol_rebuild_section_text(section, update_conclusion=(not manual_conclusion))
        if manual_conclusion:
            self._schedule_or_sync_conclusion_after_findings()

    def on_text_edited(self, section: str = "", is_conclusion: bool = False) -> None:
        self.log_action("text_edited")
        if bool(is_conclusion):
            was_manual = self._is_conclusion_manual_override()
            if not was_manual:
                self._prime_conclusion_auto_findings_for_manual_override()
            self._app.protocol_mark_conclusion_manual_override()
            return
        if str(section or "").strip():
            was_manual = False
            is_section_manual = getattr(self._app, "protocol_is_section_manual_override", None)
            if callable(is_section_manual):
                try:
                    was_manual = bool(is_section_manual(section))
                except Exception:
                    was_manual = False
            if not was_manual:
                self._prime_section_auto_findings_for_manual_override(section)
            self._app.protocol_mark_section_manual_override(section)
        self._schedule_or_sync_conclusion_after_findings()

    def rebuild_conclusion(self) -> None:
        self.log_action("rebuild_conclusion")
        if not self._app.protocol_can_rebuild_conclusion():
            return
        conclusion_text = self._app.protocol_build_conclusion_text()
        self._app.protocol_set_conclusion_text(conclusion_text)
        self._set_conclusion_auto_findings([])
        self._set_conclusion_auto_suffix("")

    def refresh_conclusion_on_demand(self) -> None:
        self.log_action("refresh_conclusion_on_demand")
        conclusion_text = self._app.protocol_build_conclusion_text()
        self._app.protocol_set_conclusion_text(conclusion_text)
        self._app.protocol_mark_conclusion_manual_override()
        self._set_conclusion_auto_findings([])
        self._set_conclusion_auto_suffix("")

    def on_conclusion_inputs_changed(self) -> None:
        self.log_action("conclusion_inputs_changed")
        self._schedule_or_sync_conclusion_after_findings()

    def collect_protocol_texts(self) -> dict:
        self.log_action("collect_protocol_texts")
        visible = set(self._app.protocol_visible_sections())
        operation_course = ""
        get_operation_course = getattr(self._app, "protocol_get_operation_course_text", None)
        if callable(get_operation_course):
            try:
                operation_course = str(get_operation_course() or "")
            except Exception:
                operation_course = ""
        operation_medical_devices = ""
        get_operation_medical_devices = getattr(self._app, "protocol_get_operation_medical_devices_text", None)
        if callable(get_operation_medical_devices):
            try:
                operation_medical_devices = str(get_operation_medical_devices() or "")
            except Exception:
                operation_medical_devices = ""
        payload: Dict[str, str] = {
            "EsophagusText": "",
            "StomachText": "",
            "DuodenumText": "",
            "ConclusionText": self._app.protocol_get_conclusion_text(),
            "OperationCourse": operation_course,
            "OperationMedicalDevices": operation_medical_devices,
        }
        section_map = (
            ("esophagus", "EsophagusText"),
            ("stomach", "StomachText"),
            ("duodenum", "DuodenumText"),
        )
        for section, target_key in section_map:
            if section in visible:
                payload[target_key] = self._app.protocol_get_section_text(section)
        return payload

from __future__ import annotations

from typing import Dict, List


class ProtocolRuntimeManualMixin:
    def _manual_section_map(self) -> Dict[str, bool]:
        value = getattr(self, "_manual_section_overrides", None)
        if not isinstance(value, dict):
            value = {}
        for section in self._sections():
            value[section] = bool(value.get(section, False))
        try:
            self._manual_section_overrides = value
        except Exception:
            pass
        return value

    def protocol_mark_section_manual_override(self, section: str) -> None:
        key = str(section or "").strip()
        if key not in self._sections():
            return
        state = self._manual_section_map()
        state[key] = True

    def protocol_mark_conclusion_manual_override(self) -> None:
        try:
            self._manual_conclusion_override = True
        except Exception:
            pass

    def _manual_conclusion_auto_findings_list(self) -> List[str]:
        raw = getattr(self, "_manual_conclusion_auto_findings", [])
        if not isinstance(raw, (list, tuple)):
            raw = []
        cleaned = [str(item or "").strip() for item in raw if str(item or "").strip()]
        try:
            self._manual_conclusion_auto_findings = list(cleaned)
        except Exception:
            pass
        return list(cleaned)

    def _manual_conclusion_auto_suffix_value(self) -> str:
        value = str(getattr(self, "_manual_conclusion_auto_suffix", "") or "")
        try:
            self._manual_conclusion_auto_suffix = value
        except Exception:
            pass
        return value

    def _manual_section_auto_findings_map(self) -> Dict[str, List[str]]:
        value = getattr(self, "_manual_section_auto_findings", None)
        if not isinstance(value, dict):
            value = {}
        for section in self._sections():
            raw_items = value.get(section, [])
            if isinstance(raw_items, (list, tuple)):
                value[section] = [str(item or "").strip() for item in raw_items if str(item or "").strip()]
            else:
                value[section] = []
        try:
            self._manual_section_auto_findings = value
        except Exception:
            pass
        return value

    def _manual_section_auto_suffix_map(self) -> Dict[str, str]:
        value = getattr(self, "_manual_section_auto_suffix", None)
        if not isinstance(value, dict):
            value = {}
        for section in self._sections():
            value[section] = str(value.get(section, "") or "")
        try:
            self._manual_section_auto_suffix = value
        except Exception:
            pass
        return value

    def protocol_clear_section_manual_override(self, section: str) -> None:
        key = str(section or "").strip()
        if key not in self._sections():
            return
        state = self._manual_section_map()
        state[key] = False
        auto_findings = self._manual_section_auto_findings_map()
        auto_findings[key] = []
        auto_suffix = self._manual_section_auto_suffix_map()
        auto_suffix[key] = ""

    def protocol_clear_manual_overrides(self) -> None:
        state = self._manual_section_map()
        for section in list(state.keys()):
            state[section] = False
        auto_findings = self._manual_section_auto_findings_map()
        auto_suffix = self._manual_section_auto_suffix_map()
        for section in self._sections():
            auto_findings[section] = []
            auto_suffix[section] = ""
        try:
            self._manual_conclusion_override = False
        except Exception:
            pass
        self.protocol_set_conclusion_auto_findings([])
        self.protocol_set_conclusion_auto_suffix("")

    def protocol_is_section_manual_override(self, section: str) -> bool:
        key = str(section or "").strip()
        return bool(self._manual_section_map().get(key, False))

    def protocol_is_conclusion_manual_override(self) -> bool:
        return bool(getattr(self, "_manual_conclusion_override", False))

    def protocol_get_conclusion_auto_findings(self) -> List[str]:
        return self._manual_conclusion_auto_findings_list()

    def protocol_set_conclusion_auto_findings(self, findings: List[str]) -> None:
        cleaned = [str(item or "").strip() for item in list(findings or []) if str(item or "").strip()]
        try:
            self._manual_conclusion_auto_findings = cleaned
        except Exception:
            pass

    def protocol_get_conclusion_auto_suffix(self) -> str:
        return self._manual_conclusion_auto_suffix_value()

    def protocol_set_conclusion_auto_suffix(self, suffix: str) -> None:
        try:
            self._manual_conclusion_auto_suffix = str(suffix or "")
        except Exception:
            pass

    def protocol_get_section_auto_findings(self, section: str) -> List[str]:
        key = str(section or "").strip()
        return list(self._manual_section_auto_findings_map().get(key, []))

    def protocol_set_section_auto_findings(self, section: str, findings: List[str]) -> None:
        key = str(section or "").strip()
        if key not in self._sections():
            return
        cleaned = [str(item or "").strip() for item in list(findings or []) if str(item or "").strip()]
        state = self._manual_section_auto_findings_map()
        state[key] = cleaned

    def protocol_get_section_auto_suffix(self, section: str) -> str:
        key = str(section or "").strip()
        return str(self._manual_section_auto_suffix_map().get(key, "") or "")

    def protocol_set_section_auto_suffix(self, section: str, suffix: str) -> None:
        key = str(section or "").strip()
        if key not in self._sections():
            return
        state = self._manual_section_auto_suffix_map()
        state[key] = str(suffix or "")

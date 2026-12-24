from __future__ import annotations

import logging
from typing import List

from endohelper.ui.finding_forms_bridge import place_findings, split_findings
from endohelper.ui.protocol_controller_findings_replacements import (
    ProtocolControllerFindingsReplacementsMixin,
)

LOGGER = logging.getLogger(__name__)
_INLINE_PREFIX = "inline:"


class ProtocolControllerFindingsMixin(ProtocolControllerFindingsReplacementsMixin):
    def _get_section_auto_findings(self, section: str) -> List[str]:
        getter = getattr(self._app, "protocol_get_section_auto_findings", None)
        if callable(getter):
            try:
                return list(getter(section) or [])
            except Exception:
                return []
        return []

    def _set_section_auto_findings(self, section: str, findings: List[str]) -> None:
        setter = getattr(self._app, "protocol_set_section_auto_findings", None)
        if callable(setter):
            try:
                setter(section, list(findings or []))
            except Exception:
                pass

    def _get_section_auto_suffix(self, section: str) -> str:
        getter = getattr(self._app, "protocol_get_section_auto_suffix", None)
        if callable(getter):
            try:
                return str(getter(section) or "")
            except Exception:
                return ""
        return ""

    def _set_section_auto_suffix(self, section: str, suffix: str) -> None:
        setter = getattr(self._app, "protocol_set_section_auto_suffix", None)
        if callable(setter):
            try:
                setter(section, str(suffix or ""))
            except Exception:
                pass

    def _normal_marker(self, pair: dict) -> str:
        # Замену целого предложения отменяем только при точном совпадении.
        return (_INLINE_PREFIX if pair.get("new") else "") + self._encode_pair_marker(pair)

    def _prime_section_auto_findings_for_manual_override(self, section: str) -> None:
        build_text = getattr(self._app, "protocol_build_section_text", None)
        selected_modules = getattr(self._app, "protocol_selected_modules_list", None)
        if not callable(build_text) or not callable(selected_modules):
            return
        try:
            selected = list(selected_modules(section) or [])
            if not selected:
                self._set_section_auto_findings(section, [])
                self._set_section_auto_suffix(section, "")
                return

            base_text = build_text(section, selected_modules=[])
            regular, descriptions = split_findings(self._app, section, selected)
            full_text = build_text(section, selected_modules=regular)
            pairs = self._diff_replacement_pairs(base_text, full_text)
            _merged, chunk_markers = self._apply_missing_findings_in_template_order(
                base_text,
                base_text,
                full_text,
                [],
                pairs=pairs,
            )
            findings = [self._encode_pair_marker(item or {}) for item in pairs]
            findings.extend(list(chunk_markers or []))
            removed = []
            _, suffix, _ = place_findings(self._app, section, descriptions, full_text, removed)
            findings.extend(self._normal_marker(pair) for pair in removed)
            self._set_section_auto_findings(section, findings)
            self._set_section_auto_suffix(section, suffix)
        except Exception:
            return

    def _sync_manual_section_text_with_findings(self, section: str, selected_modules: list) -> None:
        build_text = getattr(self._app, "protocol_build_section_text", None)
        set_text = getattr(self._app, "protocol_set_section_text", None)
        if not callable(build_text) or not callable(set_text):
            return
        try:
            current_text = self._app.protocol_get_section_text(section)
            prev_items = self._get_section_auto_findings(section)
            prev_suffix = self._get_section_auto_suffix(section)
            regular, descriptions = split_findings(self._app, section, selected_modules or [])
            # Не разбивать несколько одинаковых экземпляров на предложения.
            manual = current_text
            found = False
            if prev_suffix:
                before, found, after = current_text.rpartition(prev_suffix)
                if found:
                    manual = before.rstrip() + after
            retained = []
            edited = []
            for item in prev_items:
                if not item.startswith(_INLINE_PREFIX):
                    retained.append(item)
                    continue
                pair = self._decode_pair_marker(item[len(_INLINE_PREFIX):])
                if pair and manual.count(pair["new"]) == 1:
                    manual = manual.replace(pair["new"], pair["old"], 1)
                elif pair:
                    # Не дописывать повторно находку, изменённую вручную.
                    for name, description in list(descriptions.items()):
                        if description in pair["new"]:
                            descriptions.pop(name)
                            if item not in edited:
                                edited.append(item)
            manual_clean = self._remove_previous_auto_findings(manual, retained, "")
            base_text = build_text(section, selected_modules=[])
            full_text = build_text(section, selected_modules=regular)
            pairs = self._diff_replacement_pairs(base_text, full_text)
            replaced_text, applied_pairs = self._apply_replacement_pairs_to_manual(manual_clean, pairs)
            merged_text = replaced_text if replaced_text else manual_clean
            merged_text, chunk_markers = self._apply_missing_findings_in_template_order(
                merged_text,
                base_text,
                full_text,
                applied_pairs,
                pairs=pairs,
            )
            appended_items = [self._encode_pair_marker(item or {}) for item in applied_pairs]
            appended_items.extend(list(chunk_markers or []))
            appended_items.extend(edited)
            removed = []
            merged_text, suffix, _ = place_findings(
                self._app, section, descriptions, merged_text, removed)
            appended_items.extend(self._normal_marker(pair) for pair in removed)
            if suffix and (found or suffix != prev_suffix):
                merged_text = " ".join((merged_text.rstrip(), suffix)).strip()
            if str(merged_text) != str(current_text):
                set_text(section, merged_text)
            self._set_section_auto_findings(section, appended_items)
            self._set_section_auto_suffix(section, suffix)
        except Exception:
            return

    def _is_conclusion_manual_override(self) -> bool:
        getter = getattr(self._app, "protocol_is_conclusion_manual_override", None)
        if not callable(getter):
            return False
        try:
            return bool(getter())
        except Exception:
            return False

    def _get_conclusion_auto_findings(self) -> List[str]:
        getter = getattr(self._app, "protocol_get_conclusion_auto_findings", None)
        if not callable(getter):
            return []
        try:
            return list(getter() or [])
        except Exception:
            return []

    def _set_conclusion_auto_findings(self, findings: List[str]) -> None:
        setter = getattr(self._app, "protocol_set_conclusion_auto_findings", None)
        if callable(setter):
            try:
                setter(list(findings or []))
            except Exception:
                pass

    def _get_conclusion_auto_suffix(self) -> str:
        getter = getattr(self._app, "protocol_get_conclusion_auto_suffix", None)
        if not callable(getter):
            return ""
        try:
            return str(getter() or "")
        except Exception:
            return ""

    def _set_conclusion_auto_suffix(self, suffix: str) -> None:
        setter = getattr(self._app, "protocol_set_conclusion_auto_suffix", None)
        if callable(setter):
            try:
                setter(str(suffix or ""))
            except Exception:
                pass

    def _prime_conclusion_auto_findings_for_manual_override(self) -> None:
        build_conclusion = getattr(self._app, "protocol_build_conclusion_text", None)
        if not callable(build_conclusion):
            return
        try:
            auto_text = str(build_conclusion() or "").strip()
            findings = self._split_chunks(auto_text)
            self._set_conclusion_auto_findings(findings)
            self._set_conclusion_auto_suffix("")
        except Exception:
            return

    def _sync_manual_conclusion_with_findings(self) -> None:
        build_conclusion = getattr(self._app, "protocol_build_conclusion_text", None)
        set_conclusion = getattr(self._app, "protocol_set_conclusion_text", None)
        get_conclusion = getattr(self._app, "protocol_get_conclusion_text", None)
        if not callable(build_conclusion) or not callable(set_conclusion) or not callable(get_conclusion):
            return
        try:
            current_text = str(get_conclusion() or "")
            prev_items = self._get_conclusion_auto_findings()
            prev_suffix = self._get_conclusion_auto_suffix()
            manual_text = self._remove_previous_auto_findings(current_text, prev_items, prev_suffix)
            auto_text = str(build_conclusion() or "")
            desired_findings = self._split_chunks(auto_text)
            merged_text, appended_items, suffix = self._append_findings_to_manual(manual_text, desired_findings)
            if str(merged_text) != str(current_text):
                set_conclusion(merged_text)
            self._set_conclusion_auto_findings(appended_items)
            self._set_conclusion_auto_suffix(suffix)
        except Exception:
            return

    def _schedule_or_sync_conclusion_after_findings(self) -> None:
        if self._is_conclusion_manual_override():
            LOGGER.info("[FIX] conclusion_autosync skipped reason=manual_override")
            return
        self._set_conclusion_auto_findings([])
        self._set_conclusion_auto_suffix("")
        self._app.protocol_schedule_conclusion_rebuild()

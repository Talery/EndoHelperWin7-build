from __future__ import annotations

import tkinter as tk
from typing import List, Optional, Tuple

from endohelper.core.services.protocol_service import resolve_section_text
from endohelper.ui.finding_forms_bridge import place_findings, split_findings


class ProtocolSectionsMixin:
    def _sections(self) -> Tuple[str, ...]:
        getter = getattr(self, "_get_visible_sections", None)
        if callable(getter):
            try:
                sections = tuple(str(section or "").strip() for section in (getter() or ()))
                sections = tuple(section for section in sections if section in ("esophagus", "stomach", "duodenum"))
                if sections:
                    return sections
                is_operation_mode = getattr(self, "_is_operation_mode", None)
                if callable(is_operation_mode):
                    try:
                        if bool(is_operation_mode()):
                            return ()
                    except Exception:
                        pass
            except Exception:
                pass
        return ("esophagus", "stomach", "duodenum")

    def _render_all_modules(self) -> None:
        for section in self._sections():
            self._render_modules_checkboxes(section)

    def _rebuild_all_sections(self, update_conclusion: bool) -> None:
        for section in self._sections():
            self.rebuild_section_text(section, update_conclusion=update_conclusion)

    def modules_by_section_tuple(self):
        return (self.esophagus_modules, self.stomach_modules, self.duodenum_modules)

    def _get_section_context(self, section: str):
        if section == "esophagus":
            return self.txt_esophagus, self.esophagus_choice, self.esophagus_variants
        if section == "stomach":
            return self.txt_stomach, self.stomach_choice, self.stomach_variants
        if section == "duodenum":
            return self.txt_duodenum, self.duodenum_choice, self.duodenum_variants
        return None

    def protocol_rebuild_section_text(self, section: str, update_conclusion: bool = True) -> None:
        self._rebuild_section_text_impl(section, update_conclusion=update_conclusion)

    def protocol_visible_sections(self) -> Tuple[str, ...]:
        return self._sections()

    def _resolve_main_text(self, section: str, selected: List[str]) -> str:
        """Текст варианта до применения параметров и добавления находок."""
        ctx = self._get_section_context(section)
        if not ctx:
            return ""

        _txt, choice_var, variants = ctx
        choice = choice_var.get().strip()
        final_text, self._section_text_cache = resolve_section_text(
            cache=self._section_text_cache,
            section=section,
            choice=choice,
            variants=variants,
            selected_modules=selected,
            defaults_by_section=self.defaults_by_section,
            module_params_by_section=self.module_params,
            modules_by_section=self.modules_by_section_tuple(),
        )
        return final_text

    def protocol_build_section_text(self, section: str, selected_modules: Optional[List[str]] = None) -> str:
        if not self._get_section_context(section):
            return ""
        selected = list(selected_modules) if isinstance(selected_modules, list) else self._selected_modules_list(section)
        selected, descriptions = split_findings(self, section, selected)
        additions = []
        if getattr(self, "_compact", None):
            from endohelper.core.smart_protocol import erosion_text, structured

            for name in list(selected):
                values = self.module_params.get(section, {}).get(name, {})
                definition = getattr(self, section + "_modules").get(name)
                if (self.profile_var.get() == "gastroscopy" and values.get("site")
                      and values.get("count") and structured(section, name, definition)):
                    additions.append(erosion_text(values))
                    selected.remove(name)
        final_text = self._resolve_main_text(section, selected)
        params = self.module_params.get(section, {})
        if getattr(self, "_compact", None) and params.get("__exam__"):
            from endohelper.core.exam_parameters import apply_parameters, incomplete_text, incomplete_values

            forms = self.exam_parameters.get(section, {})
            incomplete = incomplete_values(params)
            replacing = any(forms.get(k, {}).get("action") == "paragraph" for k in params["__exam__"])
            if incomplete and replacing:
                raise ValueError("При неполном осмотре нельзя заменить весь абзац.")
            if (incomplete or replacing) and selected:
                raise ValueError("Одна из находок изменяет основной абзац. Сначала снимите её или отмените замену.")
            if incomplete:
                final_text = incomplete_text(incomplete)
            final_text, _ = apply_parameters(final_text, forms, params)
        classification_forms = getattr(self, "classifications", {}).get(section, {})
        if (getattr(self, "_compact", None) and params.get("__classifications__")
                and classification_forms):
            from endohelper.core.classifications import apply_classifications

            final_text, _ = apply_classifications(final_text, classification_forms, params)
        if descriptions:
            final_text, suffix, _ = place_findings(self, section, descriptions, final_text)
            if suffix:
                additions.append(suffix)
        return " ".join([final_text] + additions).strip() if additions else final_text

    def protocol_get_section_text(self, section: str) -> str:
        ctx = self._get_section_context(section)
        if not ctx:
            return ""
        txt = ctx[0]
        if not txt:
            return ""
        return self._get_text(txt)

    def protocol_set_section_text(self, section: str, value: str) -> None:
        ctx = self._get_section_context(section)
        if not ctx:
            return
        txt = ctx[0]
        if not txt:
            return
        self._set_text(txt, value)

    def rebuild_section_text(self, section: str, update_conclusion: bool = True):
        self._get_protocol_controller().rebuild_section_text(section, update_conclusion=update_conclusion)

    def _rebuild_section_text_impl(self, section: str, update_conclusion: bool = True):
        ctx = self._get_section_context(section)
        if not ctx:
            return

        txt, _choice_var, _variants = ctx
        final_text = self.protocol_build_section_text(section)

        if txt:
            self._set_text(txt, final_text)
        try:
            if section in self.insert_modules_applied:
                self.insert_modules_applied[section] = []
        except Exception:
            pass

        if update_conclusion:
            self.rebuild_conclusion()

    def on_esophagus_select(self):
        self._get_protocol_controller().on_variant_selected("esophagus")

    def on_stomach_select(self):
        self._get_protocol_controller().on_variant_selected("stomach")

    def on_duodenum_select(self):
        self._get_protocol_controller().on_variant_selected("duodenum")

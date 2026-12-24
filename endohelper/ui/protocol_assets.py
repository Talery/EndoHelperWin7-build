from __future__ import annotations

import os

from endohelper.core.protocol_texts import load_conclusion_aliases
from endohelper.core.services.profile_service import GASTRO_TEXTS_DIR
from endohelper.core.services.protocol_service import (
    ensure_protocol_assets,
    load_protocol_assets,
    pick_default_choice_for_section,
    pick_default_choices,
)
from endohelper.ui.app_utils import ensure_protocol_texts_near_exe, normalize_path
from endohelper.ui.finding_forms_bridge import rebuild_finding_modules

DEFAULT_TEXTS_DIR = GASTRO_TEXTS_DIR


class ProtocolAssetsMixin:
    def _section_choice_var(self, section: str):
        return {
            "esophagus": getattr(self, "esophagus_choice", None),
            "stomach": getattr(self, "stomach_choice", None),
            "duodenum": getattr(self, "duodenum_choice", None),
        }.get(str(section or "").strip())

    def _section_variants(self, section: str) -> dict:
        return {
            "esophagus": getattr(self, "esophagus_variants", {}) or {},
            "stomach": getattr(self, "stomach_variants", {}) or {},
            "duodenum": getattr(self, "duodenum_variants", {}) or {},
        }.get(str(section or "").strip(), {})

    def _set_default_choice_for_section(self, section: str) -> None:
        choice_var = self._section_choice_var(section)
        if choice_var is None:
            return
        choice_var.set(
            pick_default_choice_for_section(
                str(section or "").strip(),
                self._section_variants(section),
                self.defaults_by_section,
            )
        )

    def _reset_section_runtime_state(self, section: str) -> None:
        key = str(section or "").strip()
        try:
            self.protocol_clear_section_manual_override(key)
        except Exception:
            pass
        for var in self.modules_vars.get(key, {}).values():
            try:
                var.set(False)
            except Exception:
                pass
        self.selected_modules[key] = []
        self.insert_modules_applied[key] = []
        self.module_params[key] = {}
        for item in (self.module_param_vars.get(key, {}) or {}).values():
            if hasattr(item, "set"):
                try:
                    item.set("")
                except Exception:
                    pass
                continue
            if isinstance(item, dict):
                for var in item.values():
                    try:
                        var.set("")
                    except Exception:
                        pass

    def _resolve_texts_dir(self) -> str:
        base = self.texts_dir_var.get().strip()
        if base and os.path.isdir(base):
            return base
        get_default_texts_dir = getattr(self, "_get_default_texts_dir", None)
        if callable(get_default_texts_dir):
            base = get_default_texts_dir()
        else:
            base = normalize_path(ensure_protocol_texts_near_exe(DEFAULT_TEXTS_DIR))
        self.texts_dir_var.set(base)
        self.save_settings()
        return base

    def _clear_section_cache(self) -> None:
        try:
            self._section_text_cache.clear()
        except Exception:
            self._section_text_cache = {}

    def _update_variants_comboboxes(self) -> None:
        if self.cmb_esophagus:
            self.cmb_esophagus["values"] = list(self.esophagus_variants.keys())
        if self.cmb_stomach:
            self.cmb_stomach["values"] = list(self.stomach_variants.keys())
        if self.cmb_duodenum:
            self.cmb_duodenum["values"] = list(self.duodenum_variants.keys())

    def protocol_load_text_variants(self) -> None:
        self._load_text_variants_impl()

    def load_text_variants(self):
        self._get_protocol_controller().load_text_variants()

    def load_text_variants_preserving_texts(self) -> None:
        self._load_text_variants_impl(preserve_current_texts=True)

    def _load_text_variants_impl(self, preserve_current_texts: bool = False):
        compact = getattr(self, "_compact", None)
        if compact is not None:
            # При смене профиля load_text_variants предшествует refresh_profile_ui.
            compact.prepare_sections()
        base = self._resolve_texts_dir()
        section_template_files = {}
        section_module_files = {}
        get_template_files = getattr(self, "_get_section_template_files", None)
        if callable(get_template_files):
            try:
                section_template_files = get_template_files() or {}
            except Exception:
                section_template_files = {}
        get_module_files = getattr(self, "_get_section_module_files", None)
        if callable(get_module_files):
            try:
                section_module_files = get_module_files() or {}
            except Exception:
                section_module_files = {}

        assets = ensure_protocol_assets(
            load_protocol_assets(
                base,
                section_template_files=section_template_files,
                section_module_files=section_module_files,
            )
        )

        self.esophagus_variants, self.stomach_variants, self.duodenum_variants = assets.variants_tuple()
        self.esophagus_modules, self.stomach_modules, self.duodenum_modules = assets.modules_tuple()
        if compact is not None and hasattr(self, "profile_var"):
            from endohelper.core.exam_parameters import load_parameters, normalize_access
            from endohelper.core.finding_forms import load_forms

            profile_id = self.profile_var.get()
            if profile_id == "bronchoscopy":
                self.esophagus_variants = normalize_access(self.esophagus_variants)
            try:
                self.exam_parameters = load_parameters(base, profile_id)
            except (OSError, ValueError):
                self.exam_parameters = {}
                self.log_err("Не удалось загрузить параметры. Проверьте exam_parameters.json в папке текстов.")
            try:
                from endohelper.core.classifications import load_classifications

                self.classifications = load_classifications(base, profile_id)
            except (OSError, ValueError):
                self.classifications = {}
                self.log_err("Не удалось загрузить классификации. Проверьте classifications.json в папке текстов.")

            try:
                forms = load_forms(base, self.profile_var.get())
            except (OSError, ValueError):
                self.log_err("Не удалось загрузить формы. Проверьте finding_forms.json в папке текстов.")
            else:
                if forms:
                    rebuild_finding_modules(self, forms)
        self.defaults_by_section = assets.defaults_by_section if isinstance(assets.defaults_by_section, dict) else {}
        self.conclusion_aliases_by_section = load_conclusion_aliases(base)
        self._clear_section_cache()
        self._update_variants_comboboxes()
        current_choices = {
            section: str((self._section_choice_var(section).get() if self._section_choice_var(section) else "") or "").strip()
            for section in ("esophagus", "stomach", "duodenum")
        }
        default_choices = {
            "esophagus": "",
            "stomach": "",
            "duodenum": "",
        }
        default_choices["esophagus"], default_choices["stomach"], default_choices["duodenum"] = pick_default_choices(assets)
        if preserve_current_texts:
            for section, fallback_choice in default_choices.items():
                choice_var = self._section_choice_var(section)
                if choice_var is None:
                    continue
                current_choice = current_choices.get(section, "")
                variants = self._section_variants(section)
                choice_var.set(current_choice if current_choice and current_choice in variants else fallback_choice)
        else:
            try:
                self.protocol_clear_manual_overrides()
            except Exception:
                pass
            self.esophagus_choice.set(default_choices["esophagus"])
            self.stomach_choice.set(default_choices["stomach"])
            self.duodenum_choice.set(default_choices["duodenum"])
        self._render_all_modules()
        if preserve_current_texts:
            self.log_info(
                "Тексты протокола и наборы вариантов обновлены из txt/json без сброса текущих текстовых полей."
            )
            return
        self._rebuild_all_sections(update_conclusion=False)

        self.log_info("Тексты протокола загружены из txt/json. Дефолты переменных - из defaults.json (если есть).")
        self.rebuild_conclusion()

    def protocol_reset_defaults(self) -> None:
        self._reset_protocol_defaults_impl()

    def reset_protocol_defaults(self):
        self._get_protocol_controller().reset_protocol_defaults()
        compact = getattr(self, "_compact", None)
        if compact is not None:
            compact.drafts.start()
            compact.reflow()

    def protocol_reset_section_defaults(self, section: str) -> None:
        self._reset_protocol_section_defaults_impl(section)

    def reset_protocol_section_defaults(self, section: str) -> None:
        self._get_protocol_controller().reset_section_defaults(section)

    def _reset_protocol_section_defaults_impl(self, section: str) -> None:
        key = str(section or "").strip()
        if key not in self._sections():
            return

        self._reset_section_runtime_state(key)
        self._set_default_choice_for_section(key)

        update_conclusion = True
        is_conclusion_manual = getattr(self, "protocol_is_conclusion_manual_override", None)
        if callable(is_conclusion_manual):
            try:
                update_conclusion = not bool(is_conclusion_manual())
            except Exception:
                update_conclusion = True

        self._rebuild_section_text_impl(key, update_conclusion=update_conclusion)

        if update_conclusion:
            return
        controller_getter = getattr(self, "_get_protocol_controller", None)
        if callable(controller_getter):
            try:
                controller_getter().on_conclusion_inputs_changed()
            except Exception:
                pass

    def _reset_protocol_defaults_impl(self):
        for section in self._sections():
            self._reset_section_runtime_state(section)

        try:
            self._manual_conclusion_override = False
        except Exception:
            pass

        self._set_default_choice_for_section("esophagus")
        self._set_default_choice_for_section("stomach")
        self._set_default_choice_for_section("duodenum")

        self._rebuild_all_sections(update_conclusion=False)
        self.rebuild_conclusion()

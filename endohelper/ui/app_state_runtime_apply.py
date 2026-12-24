class AppStateRuntimeApplyMixin:
    @staticmethod
    def _app_state_module():
        from endohelper.ui import app_state as app_state_module

        return app_state_module

    def _reset_runtime_for_profile_switch(self) -> None:
        self.last_saved_file = None

        self._replacements_cache_value = None
        self._replacements_cache_fingerprint = None
        self._study_lookup_last_key = None
        self._study_no_suggestions_cache_key = None
        self._study_no_suggestions_all = ()

        cancel_lookup = getattr(self, "_cancel_pending_study_lookup", None)
        if callable(cancel_lookup):
            try:
                cancel_lookup()
            except Exception:
                pass
        set_caption = getattr(self, "_set_study_lookup_caption", None)
        if callable(set_caption):
            try:
                set_caption("Пациент: —")
            except Exception:
                pass

        for section in ("esophagus", "stomach", "duodenum"):
            self.selected_modules[section] = []
            self.insert_modules_applied[section] = []
            self.module_params[section] = {}
            self.module_param_vars[section] = {}
            self.module_param_entries[section] = {}
            self.modules_vars[section] = {}

        self._section_text_cache = {}
        self._module_param_traces = {}
        self._manual_section_overrides = {
            "esophagus": False,
            "stomach": False,
            "duodenum": False,
        }
        self._manual_section_auto_findings = {
            "esophagus": [],
            "stomach": [],
            "duodenum": [],
        }
        self._manual_section_auto_suffix = {
            "esophagus": "",
            "stomach": "",
            "duodenum": "",
        }
        self._manual_conclusion_auto_findings = []
        self._manual_conclusion_auto_suffix = ""
        self._manual_conclusion_override = False
        self.operation_protocol_no_var.set("")
        self.operation_base_var.set("")
        self.operation_start_time_var.set("")
        self.operation_end_time_var.set("")
        self.operation_anesthesiologist_var.set("")
        self.operation_assistant_var.set("")
        self._operation_bases_payload = None
        self._operation_bases_by_title = {}
        self._operation_description_base_title = ""

    def _apply_profile_settings(self, settings: dict) -> None:
        module = self._app_state_module()
        profile_id = getattr(self, "active_profile_id", module.DEFAULT_PROFILE_ID)
        self.excel_path_var.set(str(settings.get("excel_path", "")).strip())
        self.template_path_var.set(str(settings.get("template_path", "")).strip())
        self.consent_template_path_var.set(str(settings.get("consent_template_path", "")).strip())
        self.texts_dir_var.set(self._resolve_texts_dir_for_profile(settings, profile_id))
        self.default_save_dir_var.set(str(settings.get("default_save_dir", "")).strip())
        self._apply_window_geometry(settings.get("window_geometry", ""))

        self.study_no_var.set("")

        self.ignore_empty_var.set(bool(settings.get("ignore_empty", False)))
        self.auto_conclusion_var.set(bool(settings.get("auto_conclusion", True)))
        dragdrop_enabled = bool(settings.get("conclusion_dragdrop_enabled", True))
        if not module.is_enabled("conclusion_dragdrop"):
            dragdrop_enabled = False
        self.conclusion_dragdrop_enabled_var.set(dragdrop_enabled)
        self.shorten_fio_in_log_var.set(bool(settings.get("shorten_fio_in_logs", False)))

        legacy_show_base = bool(settings.get("show_base", True))
        self.show_base_esophagus_var.set(bool(settings.get("show_base_esophagus", legacy_show_base)))
        self.show_base_stomach_var.set(bool(settings.get("show_base_stomach", legacy_show_base)))
        self.show_base_duodenum_var.set(bool(settings.get("show_base_duodenum", legacy_show_base)))

        self.sheet_name_var.set(str(settings.get("sheet_name", "")).strip())
        self.use_active_sheet_var.set(bool(settings.get("use_active_sheet", True)))
        self._apply_operation_sources(settings)
        self.operation_protocol_no_var.set("")
        self.operation_base_var.set("")
        self.operation_start_time_var.set("")
        self.operation_end_time_var.set("")
        self.operation_anesthesiologist_var.set("")
        self.operation_assistant_var.set("")
        self._operation_bases_payload = None
        self._operation_bases_by_title = {}
        self._operation_description_base_title = ""

        raw_map = settings.get("column_mapping", {})
        if not isinstance(raw_map, dict):
            raw_map = {}
        self.column_mapping = {**module.COLUMN_DEFAULTS, **raw_map}

        raw_cells = settings.get("column_start_cells", {})
        if not isinstance(raw_cells, dict):
            raw_cells = {}
        self.column_start_cells = raw_cells
        self.conclusion_item_priority = module.sanitize_priority_map(settings.get("conclusion_item_priority", {}))
        self.hotkeys_map = module.normalize_hotkeys_map(settings.get("hotkeys_map", {}))
        if not module.is_enabled("hotkeys"):
            self.hotkeys_map = {}
        rebind_hotkeys = getattr(self, "_bind_app_hotkeys", None)
        if callable(rebind_hotkeys):
            try:
                rebind_hotkeys()
            except Exception:
                pass

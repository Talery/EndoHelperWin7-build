class AppStateInitVarsMixin:
    @staticmethod
    def _app_state_module():
        from endohelper.ui import app_state as app_state_module

        return app_state_module

    def _init_path_state(self, module, settings: dict) -> None:
        self.excel_path_var = module.tk.StringVar(value=str(settings.get("excel_path", "")).strip())
        self.template_path_var = module.tk.StringVar(value=str(settings.get("template_path", "")).strip())
        self.consent_template_path_var = module.tk.StringVar(value=str(settings.get("consent_template_path", "")).strip())

        texts_dir = self._resolve_texts_dir_for_profile(settings, self.active_profile_id)
        self.texts_dir_var = module.tk.StringVar(value=texts_dir)
        self.default_save_dir_var = module.tk.StringVar(value=str(settings.get("default_save_dir", "")).strip())

    def _init_operation_state(self, module, settings: dict) -> None:
        self.study_no_var = module.tk.StringVar(value="")
        self.operation_protocol_no_var = module.tk.StringVar(value="")
        self.operation_base_var = module.tk.StringVar(value="")
        self.operation_start_time_var = module.tk.StringVar(value="")
        self.operation_end_time_var = module.tk.StringVar(value="")
        self.operation_anesthesiologist_var = module.tk.StringVar(value="")
        self.operation_assistant_var = module.tk.StringVar(value="")
        self._operation_bases_payload = None
        self._operation_bases_by_title = {}
        self._operation_description_base_title = ""

    def _init_flags_state(self, module, settings: dict) -> None:
        self.ignore_empty_var = module.tk.BooleanVar(value=bool(settings.get("ignore_empty", False)))
        self.auto_conclusion_var = module.tk.BooleanVar(value=bool(settings.get("auto_conclusion", True)))
        dragdrop_enabled = bool(settings.get("conclusion_dragdrop_enabled", True))
        if not module.is_enabled("conclusion_dragdrop"):
            dragdrop_enabled = False
        self.conclusion_dragdrop_enabled_var = module.tk.BooleanVar(value=dragdrop_enabled)
        self.shorten_fio_in_log_var = module.tk.BooleanVar(value=bool(settings.get("shorten_fio_in_logs", False)))
        legacy_show_base = bool(settings.get("show_base", True))
        self.show_base_esophagus_var = module.tk.BooleanVar(
            value=bool(settings.get("show_base_esophagus", legacy_show_base))
        )
        self.show_base_stomach_var = module.tk.BooleanVar(
            value=bool(settings.get("show_base_stomach", legacy_show_base))
        )
        self.show_base_duodenum_var = module.tk.BooleanVar(
            value=bool(settings.get("show_base_duodenum", legacy_show_base))
        )

    def _apply_operation_sources(self, settings: dict) -> None:
        from endohelper.core.services.operation_table_sources_service import operation_table_sources_to_payload

        payload = operation_table_sources_to_payload(
            settings.get("operation_table_sources", []),
            settings.get("operation_default_table_source_id", ""),
        )
        if self.active_profile_id == "operation":
            # В старых профилях единственная таблица должна быть видна как «Файл 1».
            if not payload["operation_table_sources"] and str(settings.get("excel_path") or "").strip():
                source = dict(settings, id="source_1", title="Файл 1",
                              use_active_sheet=settings.get("use_active_sheet", True))
                payload = operation_table_sources_to_payload([source], "source_1")
            self.excel_path_var.set("")
        self.operation_table_sources = payload["operation_table_sources"]
        self.operation_default_table_source_id = payload["operation_default_table_source_id"]

    def _init_sheet_state(self, module, settings: dict) -> None:
        self.sheet_name_var = module.tk.StringVar(value=str(settings.get("sheet_name", "")).strip())
        self.use_active_sheet_var = module.tk.BooleanVar(value=bool(settings.get("use_active_sheet", True)))
        self._apply_operation_sources(settings)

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

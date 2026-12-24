class AppMenuSettingsHubMixin:
    @staticmethod
    def _app_menu_module():
        from endohelper.ui import app_menu as app_menu_module

        return app_menu_module

    @staticmethod
    def _normalize_operation_sources_payload(values: dict) -> dict:
        from endohelper.core.services.operation_table_sources_service import operation_table_sources_to_payload

        raw = values if isinstance(values, dict) else {}
        payload = operation_table_sources_to_payload(
            raw.get("operation_table_sources", []),
            raw.get("operation_default_table_source_id", ""),
        )
        return {
            "operation_table_sources": payload["operation_table_sources"],
            "operation_default_table_source_id": payload["operation_default_table_source_id"],
        }

    def _collect_settings_hub_values(self) -> dict:
        operation_payload = self._normalize_operation_sources_payload(
            {
                "operation_table_sources": getattr(self, "operation_table_sources", []),
                "operation_default_table_source_id": getattr(self, "operation_default_table_source_id", ""),
            }
        )
        return {
            "excel_path": self.excel_path_var.get(),
            "sheet_name": self.sheet_name_var.get(),
            "use_active_sheet": bool(self.use_active_sheet_var.get()),
            "template_path": self.template_path_var.get(),
            "consent_template_path": self.consent_template_path_var.get(),
            "texts_dir": self.texts_dir_var.get(),
            "default_save_dir": self.default_save_dir_var.get(),
            "conclusion_dragdrop_enabled": bool(self.conclusion_dragdrop_enabled_var.get()),
            "hotkeys_map": dict(getattr(self, "hotkeys_map", {}) or {}),
            "operation_table_sources": operation_payload["operation_table_sources"],
            "operation_default_table_source_id": operation_payload["operation_default_table_source_id"],
        }

    def _apply_settings_hub_values(self, values: dict) -> None:
        module = self._app_menu_module()
        payload = values if isinstance(values, dict) else {}
        operation_payload = self._normalize_operation_sources_payload(payload)
        previous_texts_dir = module.normalize_path(self.texts_dir_var.get())

        self.operation_table_sources = list(operation_payload["operation_table_sources"])
        self.operation_default_table_source_id = str(operation_payload["operation_default_table_source_id"] or "")
        # Трассировки Tk должны видеть уже обновлённые таблицы, в том числе при сбросе.
        operation = getattr(self, "active_profile_id", "") == "operation"
        self.excel_path_var.set("" if operation else str(payload.get("excel_path", "")).strip())
        self.sheet_name_var.set(str(payload.get("sheet_name", "")).strip())
        self.use_active_sheet_var.set(bool(payload.get("use_active_sheet", False)))
        self.template_path_var.set(str(payload.get("template_path", "")).strip())
        self.consent_template_path_var.set(str(payload.get("consent_template_path", "")).strip())
        self.texts_dir_var.set(str(payload.get("texts_dir", "")).strip())
        self.default_save_dir_var.set(str(payload.get("default_save_dir", "")).strip())
        self.conclusion_dragdrop_enabled_var.set(bool(payload.get("conclusion_dragdrop_enabled", True)))
        if "hotkeys_map" in payload:
            self.hotkeys_map = module.normalize_hotkeys_map(payload.get("hotkeys_map", {}))
            self._bind_app_hotkeys()
        self.save_settings()

        current_texts_dir = module.normalize_path(self.texts_dir_var.get())
        if current_texts_dir != previous_texts_dir:
            preserve_reload = getattr(self, "load_text_variants_preserving_texts", None)
            if callable(preserve_reload):
                preserve_reload()
            else:
                self.load_text_variants()

    def open_settings_hub(self):
        module = self._app_menu_module()
        profile_label = ""
        get_label = getattr(self, "_get_active_profile_button_label", None)
        if callable(get_label):
            profile_label = get_label() or ""
        owner = self._menu_owner()
        mode_kind = ""
        get_mode_kind = getattr(self, "_get_mode_kind", None)
        if callable(get_mode_kind):
            try:
                mode_kind = str(get_mode_kind() or "").strip().lower()
            except Exception:
                mode_kind = ""

        try:
            win = module.SettingsHubWindow(
                owner,
                values=self._collect_settings_hub_values(),
                on_apply=self._apply_settings_hub_values,
                get_values=self._collect_settings_hub_values,
                on_open_sheet_selector=self.open_sheet_selector,
                on_open_column_mapping=self.open_column_mapping,
                on_export_active=(self.export_active_profile_bundle if module.is_enabled("bundle_import_export") else None),
                on_export_all=(self.export_all_profiles_bundle if module.is_enabled("bundle_import_export") else None),
                on_import_bundle=(self.import_profile_bundle if module.is_enabled("bundle_import_export") else None),
                open_folder_callback=module.open_folder,
                normalize_path_fn=module.normalize_path,
                app_dir=module.get_app_dir(),
                profile_label=profile_label,
                mode_kind=mode_kind,
            )
            win.show_modal()
        except Exception as e:
            self.log_err(f"Не удалось открыть окно настроек: {e}")

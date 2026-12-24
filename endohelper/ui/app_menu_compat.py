class AppMenuCompatMixin:
    @staticmethod
    def _app_menu_module():
        from endohelper.ui import app_menu as app_menu_module

        return app_menu_module

    def _sync_bundle_mixin_deps(self):
        module = self._app_menu_module()
        import endohelper.ui.app_menu_bundle as bundle_mod

        bundle_mod.filedialog = module.filedialog
        bundle_mod.messagebox = module.messagebox
        bundle_mod.normalize_path = module.normalize_path
        bundle_mod.get_app_dir = module.get_app_dir
        bundle_mod.open_folder = module.open_folder
        bundle_mod.IMPORT_MODE_MERGE = module.IMPORT_MODE_MERGE
        bundle_mod.IMPORT_MODE_REPLACE = module.IMPORT_MODE_REPLACE
        bundle_mod.build_bundle_default_filename = module.build_bundle_default_filename
        bundle_mod.export_profile_bundle_data = module.export_profile_bundle_data
        bundle_mod.export_all_profiles_bundle_data = module.export_all_profiles_bundle_data
        bundle_mod.preview_profile_bundle_data = module.preview_profile_bundle_data
        bundle_mod.import_profile_bundle_data = module.import_profile_bundle_data
        bundle_mod.ImportPreviewWindow = module.ImportPreviewWindow

    def _sync_picker_mixin_deps(self):
        module = self._app_menu_module()
        import endohelper.ui.app_menu_pickers as pickers_mod

        pickers_mod.tk = module.tk
        pickers_mod.ttk = module.ttk
        pickers_mod.filedialog = module.filedialog
        pickers_mod.normalize_path = module.normalize_path
        pickers_mod.get_app_dir = module.get_app_dir
        pickers_mod.ensure_protocol_texts_near_exe = module.ensure_protocol_texts_near_exe
        pickers_mod.resolve_dialog_initial_dir = module.resolve_dialog_initial_dir
        pickers_mod.normalize_picked_path = module.normalize_picked_path
        pickers_mod.load_sheet_selector_data = module.load_sheet_selector_data
        pickers_mod.pick_initial_sheet_name = module.pick_initial_sheet_name
        pickers_mod.build_sheet_selector_ui_state = module.build_sheet_selector_ui_state
        pickers_mod.resolve_sheet_selection_save = module.resolve_sheet_selection_save
        pickers_mod.build_column_mapping_dialog_data = module.build_column_mapping_dialog_data
        pickers_mod.resolve_column_mapping_save = module.resolve_column_mapping_save

    def open_replacements_window(self):
        module = self._app_menu_module()
        self._sync_bundle_mixin_deps()
        return module.AppMenuBundleMixin.open_replacements_window(self)

    def open_replacements_json(self):
        module = self._app_menu_module()
        self._sync_bundle_mixin_deps()
        return module.AppMenuBundleMixin.open_replacements_json(self)

    def _confirm_import_preview(self, preview) -> bool:
        module = self._app_menu_module()
        self._sync_bundle_mixin_deps()
        return module.AppMenuBundleMixin._confirm_import_preview(self, preview)

    def export_active_profile_bundle(self):
        module = self._app_menu_module()
        if not module.is_enabled("bundle_import_export"):
            self.log_err("Экспорт/импорт бандлов отключён feature-флагом.")
            return
        self._sync_bundle_mixin_deps()
        return module.AppMenuBundleMixin.export_active_profile_bundle(self)

    def export_all_profiles_bundle(self):
        module = self._app_menu_module()
        if not module.is_enabled("bundle_import_export"):
            self.log_err("Экспорт/импорт бандлов отключён feature-флагом.")
            return
        self._sync_bundle_mixin_deps()
        return module.AppMenuBundleMixin.export_all_profiles_bundle(self)

    def import_profile_bundle(self):
        module = self._app_menu_module()
        if not module.is_enabled("bundle_import_export"):
            self.log_err("Экспорт/импорт бандлов отключён feature-флагом.")
            return
        self._sync_bundle_mixin_deps()
        return module.AppMenuBundleMixin.import_profile_bundle(self)

    def pick_excel(self):
        if getattr(self, "active_profile_id", "") == "operation":
            return self.open_settings_hub()
        module = self._app_menu_module()
        self._sync_picker_mixin_deps()
        return module.AppMenuPickersMixin.pick_excel(self)

    def pick_template(self):
        module = self._app_menu_module()
        self._sync_picker_mixin_deps()
        return module.AppMenuPickersMixin.pick_template(self)

    def pick_texts_dir(self):
        module = self._app_menu_module()
        self._sync_picker_mixin_deps()
        return module.AppMenuPickersMixin.pick_texts_dir(self)

    def pick_default_save_dir(self):
        module = self._app_menu_module()
        self._sync_picker_mixin_deps()
        return module.AppMenuPickersMixin.pick_default_save_dir(self)

    def open_sheet_selector(self):
        if getattr(self, "active_profile_id", "") == "operation":
            return self.open_settings_hub()
        module = self._app_menu_module()
        self._sync_picker_mixin_deps()
        return module.AppMenuPickersMixin.open_sheet_selector(self)

    def open_column_mapping(self):
        if getattr(self, "active_profile_id", "") == "operation":
            return self.open_settings_hub()
        module = self._app_menu_module()
        self._sync_picker_mixin_deps()
        return module.AppMenuPickersMixin.open_column_mapping(self)

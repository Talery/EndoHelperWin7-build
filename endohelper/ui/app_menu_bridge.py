from endohelper.ui.app_state_bridge import AppStateBridgeMixin


class AppMenuBridgeMixin(AppStateBridgeMixin):
    def _menu(self):
        return getattr(self, "menu_controller", None)

    def _call_menu(self, name: str, *args, **kwargs):
        menu = self._menu()
        if menu is None:
            return None
        callback = getattr(menu, name, None)
        if callable(callback):
            return callback(*args, **kwargs)
        return None

    def build_menu(self):
        return self._call_menu("build_menu")

    def refresh_base_section_menu(self):
        return self._call_menu("refresh_base_section_menu")

    def save_settings(self):
        return self._call_menu("save_settings")

    def queue_settings_save(self, delay_ms: int = 250):
        return self._call_menu("queue_settings_save", delay_ms=delay_ms)

    def on_toggle_shorten_logs(self):
        return self._call_menu("on_toggle_shorten_logs")

    def on_toggle_conclusion_dragdrop(self):
        return self._call_menu("on_toggle_conclusion_dragdrop")

    def on_toggle_show_base_section(self, section: str):
        return self._call_menu("on_toggle_show_base_section", section=section)

    def show_current_paths(self):
        return self._call_menu("show_current_paths")

    def open_default_save_dir(self):
        return self._call_menu("open_default_save_dir")

    def open_excel_table(self):
        return self._call_menu("open_excel_table")

    def open_help_manual(self):
        return self._call_menu("open_help_manual")

    def open_settings_hub(self):
        return self._call_menu("open_settings_hub")

    def open_replacements_window(self):
        return self._call_menu("open_replacements_window")

    def open_replacements_json(self):
        return self._call_menu("open_replacements_json")

    def export_active_profile_bundle(self):
        return self._call_menu("export_active_profile_bundle")

    def export_all_profiles_bundle(self):
        return self._call_menu("export_all_profiles_bundle")

    def import_profile_bundle(self):
        return self._call_menu("import_profile_bundle")

    def pick_excel(self):
        return self._call_menu("pick_excel")

    def pick_template(self):
        return self._call_menu("pick_template")

    def pick_texts_dir(self):
        return self._call_menu("pick_texts_dir")

    def pick_default_save_dir(self):
        return self._call_menu("pick_default_save_dir")

    def open_sheet_selector(self):
        return self._call_menu("open_sheet_selector")

    def open_column_mapping(self):
        return self._call_menu("open_column_mapping")

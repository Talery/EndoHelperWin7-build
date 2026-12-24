class AppStateBridgeMixin:
    def _state(self):
        return getattr(self, "state_manager", None)

    def _call_state(self, name: str, *args, **kwargs):
        state = self._state()
        if state is None:
            return None
        callback = getattr(state, name, None)
        if callable(callback):
            return callback(*args, **kwargs)
        return None

    def _apply_window_geometry(self, value: str) -> None:
        return self._call_state("_apply_window_geometry", value)

    def _migrate_profile_template_files(self, profile_id: str, texts_dir: str) -> None:
        return self._call_state("_migrate_profile_template_files", profile_id, texts_dir)

    def _migrate_profile_module_files(self, profile_id: str, texts_dir: str) -> None:
        return self._call_state("_migrate_profile_module_files", profile_id, texts_dir)

    def _profile_state_path(self) -> str:
        return self._call_state("_profile_state_path")

    def _iter_profiles(self):
        return self._call_state("_iter_profiles")

    def _get_active_profile_spec(self):
        return self._call_state("_get_active_profile_spec")

    def _get_settings_path(self) -> str:
        return self._call_state("_get_settings_path")

    def _get_replacements_path(self) -> str:
        return self._call_state("_get_replacements_path")

    def _ensure_profile_texts_dir(self, profile_id: str) -> str:
        return self._call_state("_ensure_profile_texts_dir", profile_id)

    def _resolve_texts_dir_for_profile(self, settings: dict, profile_id: str) -> str:
        return self._call_state("_resolve_texts_dir_for_profile", settings, profile_id)

    def _load_profile_settings(self, profile_id: str) -> dict:
        return self._call_state("_load_profile_settings", profile_id)

    def _get_default_texts_dir(self) -> str:
        return self._call_state("_get_default_texts_dir")

    def _get_section_titles(self) -> dict:
        return self._call_state("_get_section_titles")

    def _get_mode_kind(self) -> str:
        return self._call_state("_get_mode_kind")

    def _is_operation_mode(self) -> bool:
        return self._call_state("_is_operation_mode")

    def _get_section_template_files(self) -> dict:
        return self._call_state("_get_section_template_files")

    def _get_section_module_files(self) -> dict:
        return self._call_state("_get_section_module_files")

    def _get_visible_sections(self) -> tuple:
        return self._call_state("_get_visible_sections")

    def _is_section_visible(self, section: str) -> bool:
        return self._call_state("_is_section_visible", section)

    def _get_section_placeholders(self) -> dict:
        return self._call_state("_get_section_placeholders")

    def _placeholder_aliases(self, raw_aliases):
        return self._call_state("_placeholder_aliases", raw_aliases)

    def _expand_protocol_texts_for_profile(self, protocol_texts: dict) -> dict:
        return self._call_state("_expand_protocol_texts_for_profile", protocol_texts)

    def _get_protocol_title(self) -> str:
        return self._call_state("_get_protocol_title")

    def _get_operation_table_sources(self) -> tuple:
        return self._call_state("_get_operation_table_sources")

    def _get_operation_default_table_source_id(self) -> str:
        return self._call_state("_get_operation_default_table_source_id")

    def _get_active_profile_button_label(self) -> str:
        return self._call_state("_get_active_profile_button_label")

    def _apply_profile_window_title(self) -> None:
        return self._call_state("_apply_profile_window_title")

    def _reset_runtime_for_profile_switch(self) -> None:
        return self._call_state("_reset_runtime_for_profile_switch")

    def _apply_profile_settings(self, settings: dict) -> None:
        return self._call_state("_apply_profile_settings", settings)

    def switch_profile(self, profile_id: str) -> None:
        return self._call_state("switch_profile", profile_id)

    def init_state(self):
        return self._call_state("init_state")

from endohelper.ui.app_state_profile_meta_geometry import AppStateProfileMetaGeometryMixin


class AppStateProfileMetaSectionsMixin(AppStateProfileMetaGeometryMixin):
    def _get_active_profile_spec(self):
        module = self._app_state_module()
        return module.get_profile(getattr(self, "active_profile_id", module.DEFAULT_PROFILE_ID))

    def _get_section_titles(self) -> dict:
        spec = self._get_active_profile_spec()
        return dict(spec.section_titles)

    def _get_mode_kind(self) -> str:
        spec = self._get_active_profile_spec()
        mode = str(getattr(spec, "mode_kind", "endoscopy") or "").strip().lower()
        if mode in {"operation", "endoscopy"}:
            return mode
        return "endoscopy"

    def _is_operation_mode(self) -> bool:
        return self._get_mode_kind() == "operation"

    def _get_section_template_files(self) -> dict:
        module = self._app_state_module()
        return module.resolve_section_template_files(getattr(self, "active_profile_id", module.DEFAULT_PROFILE_ID))

    def _get_section_module_files(self) -> dict:
        module = self._app_state_module()
        return module.resolve_section_module_files(getattr(self, "active_profile_id", module.DEFAULT_PROFILE_ID))

    def _get_visible_sections(self) -> tuple:
        module = self._app_state_module()
        spec = self._get_active_profile_spec()
        sections = []
        for raw in getattr(spec, "visible_sections", module._ALL_SECTIONS):
            section = str(raw or "").strip()
            if section in module._ALL_SECTIONS:
                sections.append(section)
        if self._is_operation_mode():
            return tuple(sections)
        return tuple(sections) if sections else module._ALL_SECTIONS

    def _is_section_visible(self, section: str) -> bool:
        return str(section or "").strip() in set(self._get_visible_sections())

    def _get_section_placeholders(self) -> dict:
        spec = self._get_active_profile_spec()
        return dict(spec.section_placeholders)

    @staticmethod
    def _placeholder_aliases(raw_aliases):
        if isinstance(raw_aliases, (tuple, list, set)):
            for alias in raw_aliases:
                key = str(alias or "").strip()
                if key:
                    yield key
            return
        key = str(raw_aliases or "").strip()
        if key:
            yield key

    def _expand_protocol_texts_for_profile(self, protocol_texts: dict) -> dict:
        result = dict(protocol_texts or {})
        canonical_by_section = {
            "esophagus": "EsophagusText",
            "stomach": "StomachText",
            "duodenum": "DuodenumText",
        }
        aliases = self._get_section_placeholders()
        for section, canonical_key in canonical_by_section.items():
            canonical_value = result.get(canonical_key, "")
            for alias_key in self._placeholder_aliases(aliases.get(section, "")):
                if alias_key == canonical_key:
                    continue
                result[alias_key] = canonical_value
        return result

    def _get_protocol_title(self) -> str:
        return self._get_active_profile_spec().protocol_title

    def _get_operation_table_sources(self) -> tuple:
        values = getattr(self, "operation_table_sources", []) or []
        if not isinstance(values, list):
            values = []
        return tuple(dict(item) for item in values if isinstance(item, dict))

    def _get_operation_default_table_source_id(self) -> str:
        return str(getattr(self, "operation_default_table_source_id", "") or "")

    def _get_active_profile_button_label(self) -> str:
        return self._get_active_profile_spec().button_label

    def _apply_profile_window_title(self) -> None:
        try:
            self.title(f"EndoHelper - {self._get_active_profile_button_label()}")
        except Exception:
            pass

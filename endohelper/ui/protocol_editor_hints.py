class ProtocolEditorHintsMixin:
    @staticmethod
    def _protocol_editor_module():
        from endohelper.ui import protocol_editor as protocol_editor_module

        return protocol_editor_module

    @staticmethod
    def _module_for(instance):
        getter = getattr(instance, "_protocol_editor_module", None)
        if callable(getter):
            try:
                return getter()
            except Exception:
                pass
        return ProtocolEditorHintsMixin._protocol_editor_module()

    def _sync_module_placeholder_hints(self):
        modules_tab = getattr(self, "modules_tab", None)
        if modules_tab is None:
            return
        section = ""
        try:
            section = modules_tab.get_selected_section()
        except Exception:
            pass
        if not section:
            section = "esophagus"
        vars_by_section = self._vars_by_section if isinstance(self._vars_by_section, dict) else {}
        modules_tab.set_available_vars(vars_by_section.get(section, []))

    def refresh_variable_hints(self):
        templates_tab = getattr(self, "templates_tab", None)
        defaults_tab = getattr(self, "defaults_tab", None)
        if templates_tab is None or defaults_tab is None:
            self._vars_by_section = {}
            self._set_status("Подсказки переменных недоступны для текущего режима.", ok=True)
            return
        module = ProtocolEditorHintsMixin._module_for(self)
        texts = {}
        for fn in self.get_template_files():
            texts[fn] = templates_tab.get_raw_file_text(fn)

        vars_by_section = module.scan_vars_from_templates(
            texts,
            section_template_files=self.section_template_files,
        )
        self._vars_by_section = vars_by_section if isinstance(vars_by_section, dict) else {}

        self._sync_module_placeholder_hints()

        defaults_tab.set_available_vars(self._vars_by_section)

        self._set_status("Подсказки переменных обновлены из txt.", ok=True)
        self.schedule_preview_refresh()

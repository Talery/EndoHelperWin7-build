import os


class ProtocolEditorPreviewSourcesMixin:
    @staticmethod
    def _protocol_editor_module():
        from endohelper.ui import protocol_editor as protocol_editor_module

        return protocol_editor_module

    def _active_tab(self):
        try:
            idx = self.nb.index("current")
            return self._tabs[idx]
        except Exception:
            return None

    def _defaults_for_section(self, section: str) -> dict:
        data = getattr(self.defaults_tab, "data", {})
        if not isinstance(data, dict):
            return {}
        raw = data.get(section, {})
        if not isinstance(raw, dict):
            return {}
        return {str(k): str(v or "") for k, v in raw.items()}

    def _template_filename_for_section(self, section: str) -> str:
        module = self._protocol_editor_module()
        mapped = self.section_template_files if isinstance(self.section_template_files, dict) else {}
        filename = str(mapped.get(section, "") or "").strip()
        if filename:
            return filename
        return module.DEFAULT_SECTION_TEMPLATE_FILE.get(section, f"{section}.txt")

    def _template_preview_source(self):
        module = self._protocol_editor_module()
        filename = ""
        section = ""
        try:
            filename = self.templates_tab._selected_filename()
            section = module.section_for_template_file(filename, self.section_template_files)
        except Exception:
            pass
        if not section:
            section = "esophagus"
        try:
            choice = str(self.templates_tab.current_key or "").strip()
        except Exception:
            choice = ""
        try:
            source_text = (self.templates_tab.txt_body.get("1.0", "end") or "").rstrip()
        except Exception:
            source_text = ""

        label = self.get_section_title(section)
        title = f"\u0428\u0430\u0431\u043b\u043e\u043d: {label}"
        if choice:
            title += f" / {choice}"
        context = f"\u0424\u0430\u0439\u043b: {filename or self._template_filename_for_section(section)}"
        return section, title, source_text, context

    def _collect_module_draft_text(self) -> str:
        try:
            self.modules_tab._update_current_patch_from_form()
        except Exception:
            pass

        lines = []
        try:
            name = (self.modules_tab.ent_name.get() or "").strip()
        except Exception:
            name = ""
        if name:
            lines.append(name)

        try:
            conclusion = (self.modules_tab.ent_concl.get() or "").strip()
        except Exception:
            conclusion = ""
        if conclusion:
            lines.append(f"\u0417\u0430\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u0435: {conclusion}")

        patches = getattr(self.modules_tab, "patches", []) or []
        for patch in patches:
            if not isinstance(patch, dict):
                continue
            field = str(patch.get("field") or "").strip()
            value = str(patch.get("value") or "").strip()
            op = str(patch.get("op") or "append_field").strip()
            if op in ("insert_text", "insert"):
                if value:
                    lines.append(f"insert: {value}")
                continue
            op_label = "append" if op == "append_field" else "set"
            if field or value:
                lines.append(f"{op_label}:{field} {value}".strip())

        return "\n\n".join(lines).strip()

    def _modules_preview_source(self):
        section = ""
        try:
            section = self.modules_tab.get_selected_section()
        except Exception:
            pass
        if not section:
            section = "esophagus"

        draft_text = self._collect_module_draft_text()
        if not draft_text:
            draft_text = "(\u043c\u043e\u0434\u0443\u043b\u044c \u043f\u0443\u0441\u0442)"

        title = f"\u041c\u043e\u0434\u0443\u043b\u044c: {self.get_section_title(section)}"
        try:
            filename = self.modules_tab._selected_filename()
        except Exception:
            filename = ""
        context = f"\u0424\u0430\u0439\u043b: {filename}" if filename else ""
        return section, title, draft_text, context

    def _load_template_text_for_section(self, section: str):
        module = self._protocol_editor_module()
        filename = self._template_filename_for_section(section)
        source_text = ""
        choice = ""

        try:
            current_filename = self.templates_tab._selected_filename()
            current_section = module.section_for_template_file(current_filename, self.section_template_files)
            if current_section == section:
                source_text = (self.templates_tab.txt_body.get("1.0", "end") or "").rstrip()
                choice = str(self.templates_tab.current_key or "").strip()
                if source_text:
                    return source_text, choice, filename
        except Exception:
            pass

        path = self._path(filename)
        if os.path.exists(path):
            variants = module.load_template_variants(path)
            if variants:
                if "\u041d\u043e\u0440\u043c\u0430" in variants:
                    choice = "\u041d\u043e\u0440\u043c\u0430"
                else:
                    choice = sorted(variants.keys(), key=lambda item: str(item).lower())[0]
                source_text = str(variants.get(choice, "") or "")

        return source_text, choice, filename

    def _defaults_preview_source(self):
        section = ""
        try:
            section = self.defaults_tab._selected_section()
        except Exception:
            pass
        if not section:
            section = "esophagus"

        source_text, choice, filename = self._load_template_text_for_section(section)
        if not source_text:
            source_text = "(\u0434\u043b\u044f \u044d\u0442\u043e\u0433\u043e \u0440\u0430\u0437\u0434\u0435\u043b\u0430 \u043d\u0435\u0442 \u0442\u0435\u043a\u0441\u0442\u0430 \u0448\u0430\u0431\u043b\u043e\u043d\u0430)"
        title = f"Defaults: {self.get_section_title(section)}"
        context = f"\u0428\u0430\u0431\u043b\u043e\u043d: {filename}"
        if choice:
            context += f" / {choice}"
        return section, title, source_text, context

    def _replacements_preview_source(self):
        text = ""
        try:
            text = str(self.replacements_tab.build_preview_text() or "").strip()
        except Exception:
            text = ""
        if not text:
            text = "(\u0437\u0430\u043c\u0435\u043d\u044b \u043d\u0435 \u0437\u0430\u0434\u0430\u043d\u044b)"

        context = ""
        path = str(getattr(self, "replacements_path", "") or "").strip()
        if path:
            context = f"\u0424\u0430\u0439\u043b: {os.path.basename(path)}"
        return "esophagus", "\u0417\u0430\u043c\u0435\u043d\u044b", text, context

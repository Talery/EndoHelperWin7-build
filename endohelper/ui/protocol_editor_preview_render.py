from endohelper.ui.protocol_editor_preview_sources import ProtocolEditorPreviewSourcesMixin


class ProtocolEditorPreviewRenderMixin(ProtocolEditorPreviewSourcesMixin):
    def refresh_live_preview(self):
        module = self._protocol_editor_module()
        active = self._active_tab()
        if active is self.templates_tab:
            section, title, source_text, context = self._template_preview_source()
        elif active is self.modules_tab:
            section, title, source_text, context = self._modules_preview_source()
        elif active is self.defaults_tab:
            section, title, source_text, context = self._defaults_preview_source()
        elif active is self.replacements_tab:
            section, title, source_text, context = self._replacements_preview_source()
        else:
            section, title, source_text, context = "esophagus", "Live Preview", "", ""

        defaults = self._defaults_for_section(section)
        rendered = module.render_preview_text(source_text, defaults)
        info_parts = [
            f"\u0420\u0430\u0437\u0434\u0435\u043b: {self.get_section_title(section)}",
            f"defaults: {len(defaults)}",
        ]
        if context:
            info_parts.append(context)
        info_parts.append(f"\u043d\u0435\u0437\u0430\u043f\u043e\u043b\u043d\u0435\u043d\u043e: {len(rendered.missing_keys)}")
        info = " | ".join(info_parts)

        text = rendered.text if rendered.text else "(\u043f\u0443\u0441\u0442\u043e)"
        self.set_preview_content(
            title=title,
            text=text,
            missing_keys=rendered.missing_keys,
            missing_spans=rendered.missing_spans,
            info=info,
        )

class AppUIProfilesSectionsMixin:
    def _apply_protocol_section_visibility(self, visible_sections):
        if visible_sections is None:
            visible = {"esophagus", "stomach", "duodenum"}
        else:
            visible = set(visible_sections)
        order = ("esophagus", "stomach", "duodenum")
        options_by_section = {
            "esophagus": {"fill": "x", "padx": 10, "pady": (10, 6)},
            "stomach": {"fill": "x", "padx": 10, "pady": 6},
            "duodenum": {"fill": "x", "padx": 10, "pady": 6},
        }
        widget_by_section = {
            "esophagus": getattr(self, "sec_esophagus", None),
            "stomach": getattr(self, "sec_stomach", None),
            "duodenum": getattr(self, "sec_duodenum", None),
        }
        conclusion = getattr(self, "sec_conclusion", None)

        for section in order:
            widget = widget_by_section.get(section)
            if not widget:
                continue
            try:
                if widget.winfo_manager():
                    widget.pack_forget()
            except Exception:
                pass

        for section in order:
            if section not in visible:
                continue
            widget = widget_by_section.get(section)
            if not widget:
                continue
            try:
                if conclusion:
                    widget.pack(before=conclusion, **options_by_section[section])
                else:
                    widget.pack(**options_by_section[section])
            except Exception:
                pass

    def _should_block_protocol_scroll_up(self) -> bool:
        # Block upward wheel scroll when all visible protocol sections are collapsed.
        sections = (
            getattr(self, "sec_esophagus", None),
            getattr(self, "sec_stomach", None),
            getattr(self, "sec_duodenum", None),
            getattr(self, "sec_conclusion", None),
        )
        any_visible_section = False
        for section in sections:
            if section is None:
                continue
            try:
                if not section.winfo_manager():
                    continue
            except Exception:
                continue
            any_visible_section = True
            body = getattr(section, "body", None)
            if body is None:
                return False
            try:
                if body.winfo_manager():
                    return False
            except Exception:
                return False
        return any_visible_section

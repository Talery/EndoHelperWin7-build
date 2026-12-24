class AppUIProfilesRefreshMixin:
    def _set_collapsible_title(self, section_widget, title: str):
        if not section_widget:
            return
        try:
            section_widget.title = title
            is_opened = bool(section_widget._opened.get())
            arrow = "\u25BC" if is_opened else "\u25B6"
            section_widget.btn.configure(text=f"{arrow} {title}")
        except Exception:
            pass

    def refresh_profile_ui(self):
        # Refresh labels/buttons for current profile.
        active_profile_id = ""
        try:
            active_profile_id = (self.profile_var.get() or "").strip()
        except Exception:
            pass

        for profile_id, btn in (getattr(self, "_profile_buttons", {}) or {}).items():
            try:
                btn.configure(state=("disabled" if profile_id == active_profile_id else "normal"))
            except Exception:
                pass

        title_getter = getattr(self, "_get_protocol_title", None)
        if callable(title_getter):
            try:
                if getattr(self, "protocol_title_label", None):
                    self.protocol_title_label.configure(text=title_getter())
            except Exception:
                pass

        section_titles = {}
        visible_sections = ("esophagus", "stomach", "duodenum")
        titles_getter = getattr(self, "_get_section_titles", None)
        if callable(titles_getter):
            try:
                section_titles = titles_getter() or {}
            except Exception:
                section_titles = {}
        visible_getter = getattr(self, "_get_visible_sections", None)
        if callable(visible_getter):
            try:
                value = visible_getter()
                if value is None:
                    visible_sections = ("esophagus", "stomach", "duodenum")
                else:
                    visible_sections = tuple(value)
            except Exception:
                pass
        self._set_collapsible_title(
            getattr(self, "sec_esophagus", None),
            section_titles.get("esophagus", "\u041f\u0438\u0449\u0435\u0432\u043e\u0434"),
        )
        self._set_collapsible_title(
            getattr(self, "sec_stomach", None),
            section_titles.get("stomach", "\u0416\u0435\u043b\u0443\u0434\u043e\u043a"),
        )
        self._set_collapsible_title(
            getattr(self, "sec_duodenum", None),
            section_titles.get("duodenum", "\u0414\u041f\u041a"),
        )
        self._apply_protocol_section_visibility(visible_sections)

        mode_kind = "endoscopy"
        try:
            get_mode_kind = getattr(self, "_get_mode_kind", None)
            if callable(get_mode_kind):
                mode_kind = str(get_mode_kind() or "").strip().lower() or "endoscopy"
        except Exception:
            mode_kind = "endoscopy"
        is_operation_mode = mode_kind == "operation"
        conclusion_title = "Описание оперативного вмешательства" if is_operation_mode else "Заключение"
        self._set_collapsible_title(getattr(self, "sec_conclusion", None), conclusion_title)
        conclusion_text_label = getattr(self, "conclusion_text_label", None)
        if conclusion_text_label is not None:
            try:
                if is_operation_mode:
                    conclusion_text_label.configure(text="Текст операции (можно редактировать):")
                else:
                    conclusion_text_label.configure(text="Заключение (авто или вручную):")
            except Exception:
                pass

        protocol_header_host = getattr(self, "protocol_header_host", None)
        workspace_pane = getattr(self, "workspace_pane", None)
        run_panel_host = getattr(self, "run_panel_host", None)
        if protocol_header_host is not None:
            try:
                if is_operation_mode:
                    if protocol_header_host.winfo_manager():
                        protocol_header_host.pack_forget()
                else:
                    if not protocol_header_host.winfo_manager():
                        pack_kwargs = {"fill": "x", "padx": 10, "pady": (6, 0)}
                        if run_panel_host is not None:
                            pack_kwargs["after"] = run_panel_host
                        protocol_header_host.pack(**pack_kwargs)
            except Exception:
                pass
        if workspace_pane is not None:
            try:
                if not workspace_pane.winfo_manager():
                    pack_kwargs = {"fill": "both", "expand": True, "padx": 10, "pady": (6, 10)}
                    if protocol_header_host is not None and protocol_header_host.winfo_manager():
                        pack_kwargs["after"] = protocol_header_host
                    elif run_panel_host is not None:
                        pack_kwargs["after"] = run_panel_host
                    workspace_pane.pack(**pack_kwargs)
            except Exception:
                pass

        refresh_operation_mode_ui = getattr(self, "refresh_operation_mode_ui", None)
        if callable(refresh_operation_mode_ui):
            try:
                refresh_operation_mode_ui()
            except Exception:
                pass
        compact = getattr(self, "_compact", None)
        if compact is not None:
            compact.refresh()
        refresh_base_menu = getattr(self, "refresh_base_section_menu", None)
        if callable(refresh_base_menu):
            try:
                refresh_base_menu()
            except Exception:
                pass

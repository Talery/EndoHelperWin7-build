class AppMenuBaseSectionsMixin:
    @staticmethod
    def _app_menu_module():
        from endohelper.ui import app_menu as app_menu_module

        return app_menu_module

    def _get_section_titles_for_menu(self):
        module = self._app_menu_module()
        return module.get_section_titles_for_menu(getattr(self, "_get_section_titles", None))

    def _get_visible_sections_for_menu(self):
        module = self._app_menu_module()
        return module.get_visible_sections_for_menu(
            getattr(self, "_get_visible_sections", None),
            tuple(self._BASE_SECTION_DEFAULT_TITLES.keys()),
        )

    def _section_var_for_menu(self, section: str):
        return {
            "esophagus": self.show_base_esophagus_var,
            "stomach": self.show_base_stomach_var,
            "duodenum": self.show_base_duodenum_var,
        }.get(section)

    def _section_label_for_menu(self, section: str, section_titles: dict):
        module = self._app_menu_module()
        return module.section_label_for_menu(
            section=section,
            section_titles=section_titles or {},
            default_titles=self._BASE_SECTION_DEFAULT_TITLES,
        )

    def _rebuild_base_section_menu(self):
        base_menu = getattr(self, "_base_menu", None)
        if not base_menu:
            return
        try:
            base_menu.delete(0, "end")
        except Exception:
            return

        section_titles = self._get_section_titles_for_menu()
        for section in self._get_visible_sections_for_menu():
            var = self._section_var_for_menu(section)
            if var is None:
                continue
            base_menu.add_checkbutton(
                label=self._section_label_for_menu(section, section_titles),
                variable=var,
                command=lambda sec=section: self.on_toggle_show_base_section(sec),
            )

    def refresh_base_section_menu(self):
        self._rebuild_base_section_menu()

class AppMenuActionsMixin:
    @staticmethod
    def _app_menu_module():
        from endohelper.ui import app_menu as app_menu_module

        return app_menu_module

    def on_toggle_shorten_logs(self):
        # Handle "shorten FIO in logs" toggle.
        module = self._app_menu_module()
        self.save_settings()
        self.log_info(module.format_shorten_logs_state_message(bool(self.shorten_fio_in_log_var.get())))

    def on_toggle_conclusion_dragdrop(self):
        module = self._app_menu_module()
        if not module.is_enabled("conclusion_dragdrop"):
            try:
                self.conclusion_dragdrop_enabled_var.set(False)
            except Exception:
                pass
            self.log_err("Drag-and-drop заключения отключён feature-флагом.")
            return
        self.save_settings()
        state = "включено" if bool(self.conclusion_dragdrop_enabled_var.get()) else "выключено"
        self.log_info(f"Drag-and-drop заключения: {state}")

    def on_toggle_show_base_section(self, section: str):
        # Handle per-section "show base line" toggle.
        module = self._app_menu_module()
        self.save_settings()
        try:
            self.apply_base_visibility()
        except Exception:
            pass
        var_by_section = {
            "esophagus": self.show_base_esophagus_var,
            "stomach": self.show_base_stomach_var,
            "duodenum": self.show_base_duodenum_var,
        }
        var = var_by_section.get(section)
        shown = bool(var.get()) if var is not None else False
        self.log_info(
            module.format_base_section_state_message(
                section,
                shown,
                section_titles=self._get_section_titles_for_menu(),
            )
        )

    def show_current_paths(self):
        # Print current configured paths and options to log.
        module = self._app_menu_module()
        profile_label = None
        get_label = getattr(self, "_get_active_profile_button_label", None)
        if callable(get_label):
            profile_label = get_label()
        if profile_label:
            self.log_info(f"Режим: {profile_label}")

        try:
            table = self._resolve_study_table_context()
        except ValueError as exc:
            self.log_err(str(exc))
            table = {}
        lines = module.build_current_paths_log_lines(
            excel_path=table.get("excel_path", ""),
            template_path=self.template_path_var.get(),
            consent_template_path=self.consent_template_path_var.get(),
            sheet_name=table.get("sheet_name", ""),
            use_active_sheet=table.get("use_active_sheet", False),
            texts_dir=self.texts_dir_var.get(),
            default_save_dir=self.default_save_dir_var.get(),
            shorten_fio_in_logs=bool(self.shorten_fio_in_log_var.get()),
            show_base_esophagus=bool(self.show_base_esophagus_var.get()),
            show_base_stomach=bool(self.show_base_stomach_var.get()),
            show_base_duodenum=bool(self.show_base_duodenum_var.get()),
            section_titles=self._get_section_titles_for_menu(),
        )
        for line in lines:
            self.log_info(line)

    def open_default_save_dir(self):
        # Open configured default save folder.
        module = self._app_menu_module()
        try:
            path = module.ensure_existing_dir(
                path=self.default_save_dir_var.get(),
                is_dir=module.os.path.isdir,
                error_message="Папка сохранения по умолчанию не задана или не существует",
            )
        except module.ValidationError as e:
            self.log_err(str(e))
            return
        module.open_folder(path)

    def open_excel_table(self):
        module = self._app_menu_module()
        try:
            table = self._resolve_study_table_context()
            table_path = table["excel_path"]
        except ValueError as exc:
            self.log_err(str(exc))
            return
        if not table_path:
            self.log_err("Сначала выбери таблицу (.xlsx/.xlsm/.ods).")
            return
        if not module.os.path.isfile(table_path):
            if getattr(self, "active_profile_id", "") == "operation":
                self.log_err(f"Проверьте «{table['source_title']}» в настройках. Таблица не найдена: {table_path}")
            else:
                self.log_err(f"Таблица не найдена: {table_path}")
            return
        module.open_path(table_path)
        self.log_info(f"Открыта таблица: {table_path}")

    def open_help_manual(self):
        module = self._app_menu_module()
        profile_label = ""
        get_label = getattr(self, "_get_active_profile_button_label", None)
        if callable(get_label):
            profile_label = get_label() or ""
        try:
            module.show_help_manual_window(self, profile_label=profile_label)
        except Exception as e:
            self.log_err(f"Не удалось открыть окно помощи: {e}")

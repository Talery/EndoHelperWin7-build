from endohelper.core.services.doc_templates import template_initial_dir


class AppMenuPickersBasicMixin:
    @staticmethod
    def _app_menu_pickers_module():
        from endohelper.ui import app_menu_pickers as app_menu_pickers_module

        return app_menu_pickers_module

    def _resolve_menu_owner(self):
        get_owner = getattr(self, "_menu_owner", None)
        if callable(get_owner):
            try:
                owner = get_owner()
                if owner is not None:
                    return owner
            except Exception:
                pass
        owner = getattr(self, "_app", None)
        if owner is not None:
            return owner
        return self

    def pick_excel(self):
        # Pick table file.
        module = self._app_menu_pickers_module()
        path = module.filedialog.askopenfilename(
            title="Выбери таблицу",
            filetypes=[("Таблицы", "*.xlsx *.xlsm *.ods"), ("All files", "*.*")],
        )
        selected = module.normalize_picked_path(path, module.normalize_path)
        if selected:
            self.excel_path_var.set(selected)
            self.log_ok(f"Таблица выбрана: {self.excel_path_var.get()}")
            self.save_settings()

    def pick_template(self):
        # Pick protocol template file.
        module = self._app_menu_pickers_module()
        path = module.filedialog.askopenfilename(
            title="Выбери шаблон протокола",
            initialdir=template_initial_dir(module.get_app_dir(), self.template_path_var.get()),
            filetypes=[("Шаблоны", "*.doc *.docx *.docm *.dotx *.dotm *.odt"), ("All files", "*.*")],
        )
        selected = module.normalize_picked_path(path, module.normalize_path)
        if selected:
            self.template_path_var.set(selected)
            self.log_ok(f"Шаблон выбран: {self.template_path_var.get()}")
            self.save_settings()

    def pick_texts_dir(self):
        # Pick folder with txt protocol variants.
        module = self._app_menu_pickers_module()
        fallback_dir = module.normalize_path(module.ensure_protocol_texts_near_exe(module.DEFAULT_TEXTS_DIR))
        get_default_texts_dir = getattr(self, "_get_default_texts_dir", None)
        if callable(get_default_texts_dir):
            fallback_dir = get_default_texts_dir()

        initial = module.resolve_dialog_initial_dir(
            current_dir=self.texts_dir_var.get(),
            fallback_dir=fallback_dir,
            is_dir=module.os.path.isdir,
        )

        path = module.filedialog.askdirectory(
            title="Выбери папку, где лежат txt варианты протокола",
            initialdir=initial,
            mustexist=True,
        )
        selected = module.normalize_picked_path(path, module.normalize_path)
        if selected:
            self.texts_dir_var.set(selected)
            self.log_ok(f"Папка txt: {self.texts_dir_var.get()}")
            self.save_settings()
            self.load_text_variants()

    def pick_default_save_dir(self):
        # Pick default save folder.
        module = self._app_menu_pickers_module()
        initial = module.resolve_dialog_initial_dir(
            current_dir=self.default_save_dir_var.get(),
            fallback_dir=module.get_app_dir(),
            is_dir=module.os.path.isdir,
        )

        path = module.filedialog.askdirectory(
            title="Выбери папку, которая будет открываться по умолчанию при сохранении",
            initialdir=initial,
            mustexist=True,
        )
        selected = module.normalize_picked_path(path, module.normalize_path)
        if selected:
            self.default_save_dir_var.set(selected)
            self.log_ok(f"Папка сохранения по умолчанию: {self.default_save_dir_var.get()}")
            self.save_settings()

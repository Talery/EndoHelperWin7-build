class AppMenuBundleReplacementsMixin:
    @staticmethod
    def _app_menu_bundle_module():
        from endohelper.ui import app_menu_bundle as app_menu_bundle_module

        return app_menu_bundle_module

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

    def open_replacements_window(self):
        module = self._app_menu_bundle_module()
        path = ""
        get_path = getattr(self, "_get_replacements_path", None)
        if callable(get_path):
            path = get_path() or ""
        profile_label = ""
        get_label = getattr(self, "_get_active_profile_button_label", None)
        if callable(get_label):
            profile_label = get_label() or ""
        module.ReplacementsWindow(
            self._resolve_menu_owner(),
            self.log_ok,
            self.log_info,
            self.log_err,
            replacements_path=path,
            profile_label=profile_label,
        )

    def open_replacements_json(self):
        module = self._app_menu_bundle_module()
        path = ""
        get_path = getattr(self, "_get_replacements_path", None)
        if callable(get_path):
            path = get_path() or ""
        device, doctor, nurse = module.load_replacements(path or None)
        saved = module.save_replacements(device, doctor, nurse, path or None)
        if not saved:
            self.log_err("Не удалось сохранить файл замен перед открытием папки.")
            return
        target_path = path or module.os.path.join(module.get_app_dir(), "replacements.json")
        self.log_info(f"{module.os.path.basename(target_path)}: {target_path}")
        module.open_folder(module.os.path.dirname(target_path) or module.get_app_dir())

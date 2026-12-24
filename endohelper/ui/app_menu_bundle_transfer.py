class AppMenuBundleTransferMixin:
    @staticmethod
    def _app_menu_bundle_module():
        from endohelper.ui import app_menu_bundle as app_menu_bundle_module

        return app_menu_bundle_module

    def _active_profile_id_for_bundle(self) -> str:
        module = self._app_menu_bundle_module()
        raw = getattr(self, "active_profile_id", module.DEFAULT_PROFILE_ID)
        return module.normalize_profile_id(raw)

    def _reload_after_profile_bundle_import(self, imported_profile_ids: tuple) -> None:
        active_profile_id = self._active_profile_id_for_bundle()
        if active_profile_id not in set(imported_profile_ids or ()):
            return

        load_settings_fn = getattr(self, "_load_profile_settings", None)
        apply_settings_fn = getattr(self, "_apply_profile_settings", None)
        if callable(load_settings_fn) and callable(apply_settings_fn):
            try:
                settings = load_settings_fn(active_profile_id)
                apply_settings_fn(settings)
            except Exception as e:
                self.log_err(f"Не удалось применить импортированные настройки профиля: {e}")
                return

        try:
            self.load_text_variants()
        except Exception as e:
            self.log_err(f"Не удалось перезагрузить тексты профиля после импорта: {e}")
            return

        refresh_profile_ui = getattr(self, "refresh_profile_ui", None)
        if callable(refresh_profile_ui):
            try:
                refresh_profile_ui()
            except Exception:
                pass

        try:
            self.apply_base_visibility()
        except Exception:
            pass

    def _confirm_import_preview(self, preview):
        module = self._app_menu_bundle_module()
        try:
            win = module.ImportPreviewWindow(self._resolve_menu_owner(), preview)
            confirmed = bool(win.show_modal())
            selected_scopes = ()
            get_scopes = getattr(win, "selected_scopes", None)
            if callable(get_scopes):
                try:
                    selected_scopes = tuple(get_scopes() or ())
                except Exception:
                    selected_scopes = ()
            return confirmed, selected_scopes
        except Exception as e:
            self.log_err(f"Не удалось открыть окно предпросмотра импорта: {e}")
            return False, ()

    def export_active_profile_bundle(self):
        module = self._app_menu_bundle_module()
        profile_id = self._active_profile_id_for_bundle()
        path = module.filedialog.asksaveasfilename(
            title="Экспорт текущего профиля",
            initialdir=module.get_app_dir(),
            initialfile=module.build_bundle_default_filename(profile_id=profile_id),
            defaultextension=".ehprofile.zip",
            filetypes=[
                ("EndoHelper profile bundle", "*.ehprofile.zip"),
                ("Zip archive", "*.zip"),
                ("All files", "*.*"),
            ],
        )
        selected = module.normalize_picked_path(path, module.normalize_path)
        if not selected:
            return

        try:
            result = module.export_profile_bundle_data(
                app_dir=module.get_app_dir(),
                profile_id=profile_id,
                destination_path=selected,
            )
        except Exception as e:
            self.log_err(f"Не удалось экспортировать профиль: {e}")
            return

        self.log_ok(
            f"Профиль экспортирован: {result.bundle_path} "
            f"(файлов: {result.files_count})"
        )

    def export_all_profiles_bundle(self):
        module = self._app_menu_bundle_module()
        path = module.filedialog.asksaveasfilename(
            title="Экспорт всех профилей",
            initialdir=module.get_app_dir(),
            initialfile=module.build_bundle_default_filename(profile_id=None),
            defaultextension=".ehbundle.zip",
            filetypes=[
                ("EndoHelper profiles bundle", "*.ehbundle.zip"),
                ("Zip archive", "*.zip"),
                ("All files", "*.*"),
            ],
        )
        selected = module.normalize_picked_path(path, module.normalize_path)
        if not selected:
            return

        try:
            result = module.export_all_profiles_bundle_data(
                app_dir=module.get_app_dir(),
                destination_path=selected,
            )
        except Exception as e:
            self.log_err(f"Не удалось экспортировать профили: {e}")
            return

        self.log_ok(
            f"Профили экспортированы: {result.bundle_path} "
            f"(профилей: {len(result.profile_ids)}, файлов: {result.files_count})"
        )

    def import_profile_bundle(self):
        module = self._app_menu_bundle_module()
        path = module.filedialog.askopenfilename(
            title="Импорт профиля/пакета",
            initialdir=module.get_app_dir(),
            filetypes=[
                ("EndoHelper bundles", "*.ehprofile.zip *.ehbundle.zip *.zip"),
                ("Zip archive", "*.zip"),
                ("All files", "*.*"),
            ],
        )
        selected = module.normalize_picked_path(path, module.normalize_path)
        if not selected:
            return

        answer = module.messagebox.askyesnocancel(
            "Режим импорта",
            "Заменить существующие данные?\n\nДа - полностью заменить\nНет - объединить\nОтмена - отменить",
        )
        if answer is None:
            self.log_info("Импорт отменён.")
            return
        mode = module.IMPORT_MODE_REPLACE if bool(answer) else module.IMPORT_MODE_MERGE

        try:
            preview = module.preview_profile_bundle_data(
                app_dir=module.get_app_dir(),
                bundle_path=selected,
                mode=mode,
            )
        except Exception as e:
            self.log_err(f"Не удалось подготовить предпросмотр импорта: {e}")
            return

        preview_result = self._confirm_import_preview(preview)
        if isinstance(preview_result, tuple):
            apply_confirmed = bool(preview_result[0])
            selected_scopes = tuple(preview_result[1] or ())
        else:
            apply_confirmed = bool(preview_result)
            selected_scopes = ()

        if not apply_confirmed:
            self.log_info("Импорт отменён после предпросмотра.")
            return

        if not selected_scopes:
            selected_scopes = tuple(module.IMPORT_SCOPES_DEFAULT)

        import_kwargs = {}
        if set(selected_scopes) != set(module.IMPORT_SCOPES_DEFAULT):
            import_kwargs["include_scopes"] = selected_scopes

        try:
            result = module.import_profile_bundle_data(
                app_dir=module.get_app_dir(),
                bundle_path=selected,
                mode=mode,
                **import_kwargs,
            )
        except Exception as e:
            self.log_err(f"Не удалось импортировать пакет: {e}")
            return

        self._reload_after_profile_bundle_import(result.profile_ids)
        self.log_ok(
            f"Импорт завершён: {module.os.path.basename(result.bundle_path)} "
            f"(режим: {result.mode}, профилей: {len(result.profile_ids)}, файлов: {result.files_count})"
        )

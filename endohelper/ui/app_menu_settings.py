class AppMenuSettingsMixin:
    @staticmethod
    def _app_menu_module():
        from endohelper.ui import app_menu as app_menu_module

        return app_menu_module

    def _get_window_geometry_for_settings(self) -> str:
        getter = getattr(self, "geometry", None)
        if not callable(getter):
            return ""
        try:
            return str(getter() or "").strip()
        except Exception:
            return ""

    def _build_settings_payload(self):
        # Build normalized settings payload.
        module = self._app_menu_module()
        payload = module.build_settings_payload(
            excel_path=self.excel_path_var.get(),
            template_path=self.template_path_var.get(),
            consent_template_path=self.consent_template_path_var.get(),
            texts_dir=self.texts_dir_var.get(),
            default_save_dir=self.default_save_dir_var.get(),
            study_no="",
            ignore_empty=bool(self.ignore_empty_var.get()),
            auto_conclusion=bool(self.auto_conclusion_var.get()),
            conclusion_dragdrop_enabled=bool(self.conclusion_dragdrop_enabled_var.get()),
            shorten_fio_in_logs=bool(self.shorten_fio_in_log_var.get()),
            show_base_esophagus=bool(self.show_base_esophagus_var.get()),
            show_base_stomach=bool(self.show_base_stomach_var.get()),
            show_base_duodenum=bool(self.show_base_duodenum_var.get()),
            sheet_name=self.sheet_name_var.get(),
            use_active_sheet=bool(self.use_active_sheet_var.get()),
            conclusion_item_priority=getattr(self, "conclusion_item_priority", {}),
            column_mapping=getattr(self, "column_mapping", {}),
            column_start_cells=getattr(self, "column_start_cells", {}),
            hotkeys_map=getattr(self, "hotkeys_map", {}),
            operation_table_sources=getattr(self, "operation_table_sources", []),
            operation_default_table_source_id=getattr(self, "operation_default_table_source_id", ""),
            normalize_path=module.normalize_path,
            window_geometry=self._get_window_geometry_for_settings(),
        )
        return payload

    def _cancel_pending_settings_save(self):
        job = getattr(self, "_settings_save_job", None)
        if not job:
            return
        try:
            self.after_cancel(job)
        except Exception:
            pass
        self._settings_save_job = None

    def _cancel_pending_settings_feedback(self):
        job = getattr(self, "_settings_saved_feedback_job", None)
        if not job:
            return
        try:
            self.after_cancel(job)
        except Exception:
            pass
        self._settings_saved_feedback_job = None

    def _show_settings_saved_feedback(self, duration_ms: int = 1100):
        title_fn = getattr(self, "title", None)
        after_fn = getattr(self, "after", None)
        if not callable(title_fn) or not callable(after_fn):
            return
        marker = " | ✓ Сохранено"
        try:
            base_title = str(title_fn() or "").rstrip()
        except Exception:
            return
        if base_title.endswith(marker):
            base_title = base_title[: -len(marker)].rstrip()
        if not base_title:
            return
        try:
            title_fn(f"{base_title}{marker}")
        except Exception:
            return

        self._cancel_pending_settings_feedback()

        def _restore():
            self._settings_saved_feedback_job = None
            try:
                current = str(title_fn() or "").rstrip()
            except Exception:
                return
            if current.endswith(marker):
                try:
                    title_fn(base_title)
                except Exception:
                    pass

        try:
            self._settings_saved_feedback_job = after_fn(int(duration_ms), _restore)
        except Exception:
            self._settings_saved_feedback_job = None

    def save_settings(self):
        # Save current settings immediately (profile-aware).
        module = self._app_menu_module()
        self._cancel_pending_settings_save()
        payload = self._build_settings_payload()
        path = None
        resolve_path = getattr(self, "_get_settings_path", None)
        if callable(resolve_path):
            path = resolve_path()
        saved = module.save_settings(payload, path)
        if saved:
            self._settings_save_failed = False
            self._show_settings_saved_feedback()
            return
        if not self._settings_save_failed:
            self.log_err("Не удалось сохранить настройки (ошибка записи).")
        self._settings_save_failed = True

    def queue_settings_save(self, delay_ms: int = 250):
        # Debounced settings persistence for high-frequency UI events.
        if delay_ms <= 0:
            self.save_settings()
            return

        self._cancel_pending_settings_save()

        def _flush():
            self._settings_save_job = None
            self.save_settings()

        try:
            self._settings_save_job = self.after(delay_ms, _flush)
        except Exception:
            self.save_settings()

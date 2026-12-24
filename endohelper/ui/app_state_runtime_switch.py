from endohelper.ui.app_state_runtime_apply import AppStateRuntimeApplyMixin


class AppStateRuntimeSwitchMixin(AppStateRuntimeApplyMixin):
    def switch_profile(self, profile_id: str) -> None:
        module = self._app_state_module()
        target_id = module.normalize_profile_id(profile_id)
        current_id = module.normalize_profile_id(getattr(self, "active_profile_id", module.DEFAULT_PROFILE_ID))
        if target_id == current_id:
            refresh_ui = getattr(self, "refresh_profile_ui", None)
            if callable(refresh_ui):
                refresh_ui()
            return

        cancel_pending = getattr(self, "_cancel_pending_settings_save", None)
        if callable(cancel_pending):
            try:
                cancel_pending()
            except Exception:
                pass

        save_settings_fn = getattr(self, "save_settings", None)
        if callable(save_settings_fn):
            try:
                save_settings_fn()
            except Exception:
                pass

        compact = getattr(self, "_compact", None)
        if compact is not None:
            compact.drafts.pause()
        self.active_profile_id = target_id
        self.profile_var.set(target_id)
        module.save_active_profile(target_id, self._profile_state_path())

        settings = self._load_profile_settings(target_id)
        self._apply_profile_settings(settings)
        self._reset_runtime_for_profile_switch()
        self._apply_profile_window_title()

        try:
            self.load_text_variants()
        except Exception as exc:
            log_err = getattr(self, "log_err", None)
            if callable(log_err):
                log_err(
                    "\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c "
                    f"\u0437\u0430\u0433\u0440\u0443\u0437\u0438\u0442\u044c "
                    f"\u0434\u0430\u043d\u043d\u044b\u0435 \u043f\u0440\u043e\u0444\u0438\u043b\u044f: {exc}"
                )
            return

        refresh_ui = getattr(self, "refresh_profile_ui", None)
        if callable(refresh_ui):
            try:
                refresh_ui()
            except Exception:
                pass
        try:
            self.apply_base_visibility()
        except Exception:
            pass
        if compact is not None:
            compact.drafts.start()
        queue_lookup = getattr(self, "queue_study_lookup", None)
        if callable(queue_lookup):
            queue_lookup()
        log_ok = getattr(self, "log_ok", None)
        if callable(log_ok):
            log_ok(
                f"\u0420\u0435\u0436\u0438\u043c \u043f\u0435\u0440\u0435\u043a\u043b\u044e\u0447\u0451\u043d: "
                f"{self._get_active_profile_button_label()}"
            )

from endohelper.ui.app_ui_operation_controls_base import (
    AppUIOperationControlsBaseMixin,
)


class AppUIOperationControlsVisibilityMixin(AppUIOperationControlsBaseMixin):
    def _supports_consent_generation(self) -> bool:
        get_profile = getattr(self, "_get_active_profile_spec", None)
        if not callable(get_profile):
            return False
        try:
            spec = get_profile()
        except Exception:
            return False
        profile_id = str(getattr(spec, "profile_id", "") or "").strip().lower()
        return profile_id in {"gastroscopy", "colonoscopy", "bronchoscopy"}

    def refresh_operation_mode_ui(self) -> None:
        is_operation = self._is_operation_mode_active()
        supports_consent = getattr(self, "_supports_consent_generation", None)
        show_consent = (not is_operation) and (bool(supports_consent()) if callable(supports_consent) else False)

        if is_operation:
            try:
                self.refresh_operation_bases()
            except Exception:
                pass
            self._sync_operation_description_from_selected_base(force=False)
        else:
            try:
                self._operation_description_base_title = ""
            except Exception:
                pass

        operation_widgets = (
            (getattr(self, "lbl_operation_protocol_no", None), {"side": "left", "padx": (0, 6)}),
            (getattr(self, "ent_operation_protocol_no", None), {"side": "left"}),
            (getattr(self, "operation_row", None), {"fill": "x", "pady": (6, 0)}),
        )
        for widget, pack_kwargs in operation_widgets:
            if widget is None:
                continue
            try:
                if is_operation:
                    if not widget.winfo_manager():
                        widget.pack(**pack_kwargs)
                else:
                    if widget.winfo_manager():
                        widget.pack_forget()
            except Exception:
                pass

        for widget in (
            getattr(self, "chk_ignore_empty", None),
            getattr(self, "chk_auto_conclusion", None),
        ):
            if widget is None:
                continue
            try:
                if is_operation:
                    if widget.winfo_manager():
                        widget.pack_forget()
                else:
                    if not widget.winfo_manager():
                        widget.pack(side="left", padx=14)
            except Exception:
                pass

        txt_conclusion = getattr(self, "txt_conclusion", None)
        if txt_conclusion is not None:
            try:
                txt_conclusion.configure(height=(18 if is_operation else 3))
            except Exception:
                pass

        btn_consent = getattr(self, "btn_consent", None)
        if btn_consent is not None:
            try:
                if show_consent:
                    if not btn_consent.winfo_manager():
                        btn_consent.pack(side="left", padx=6)
                else:
                    if btn_consent.winfo_manager():
                        btn_consent.pack_forget()
            except Exception:
                pass

        btn_refresh_conclusion = getattr(self, "btn_refresh_conclusion", None)
        if btn_refresh_conclusion is not None:
            try:
                btn_refresh_conclusion.configure(state=("disabled" if is_operation else "normal"))
            except Exception:
                pass

        operation_course_label = getattr(self, "operation_course_text_label", None)
        if operation_course_label is not None:
            try:
                if is_operation:
                    if not operation_course_label.winfo_manager():
                        operation_course_label.pack(anchor="w", pady=(6, 2))
                else:
                    if operation_course_label.winfo_manager():
                        operation_course_label.pack_forget()
            except Exception:
                pass

        operation_course_wrap = getattr(self, "operation_course_text_wrap", None)
        if operation_course_wrap is None:
            txt_operation_course = getattr(self, "txt_operation_course", None)
            if txt_operation_course is not None and hasattr(txt_operation_course, "winfo_parent") and hasattr(
                txt_operation_course, "nametowidget"
            ):
                try:
                    operation_course_wrap = txt_operation_course.nametowidget(txt_operation_course.winfo_parent())
                except Exception:
                    operation_course_wrap = None
        if operation_course_wrap is not None:
            try:
                if is_operation:
                    if not operation_course_wrap.winfo_manager():
                        operation_course_wrap.pack(fill="both", expand=True, padx=6, pady=(0, 6))
                else:
                    if operation_course_wrap.winfo_manager():
                        operation_course_wrap.pack_forget()
            except Exception:
                pass

        operation_medical_devices_label = getattr(self, "operation_medical_devices_text_label", None)
        if operation_medical_devices_label is not None:
            try:
                if is_operation:
                    if not operation_medical_devices_label.winfo_manager():
                        operation_medical_devices_label.pack(anchor="w", pady=(6, 2))
                else:
                    if operation_medical_devices_label.winfo_manager():
                        operation_medical_devices_label.pack_forget()
            except Exception:
                pass

        operation_medical_devices_wrap = getattr(self, "operation_medical_devices_text_wrap", None)
        if operation_medical_devices_wrap is None:
            txt_operation_medical_devices = getattr(self, "txt_operation_medical_devices", None)
            if txt_operation_medical_devices is not None and hasattr(
                txt_operation_medical_devices, "winfo_parent"
            ) and hasattr(txt_operation_medical_devices, "nametowidget"):
                try:
                    operation_medical_devices_wrap = txt_operation_medical_devices.nametowidget(
                        txt_operation_medical_devices.winfo_parent()
                    )
                except Exception:
                    operation_medical_devices_wrap = None
        if operation_medical_devices_wrap is not None:
            try:
                if is_operation:
                    if not operation_medical_devices_wrap.winfo_manager():
                        operation_medical_devices_wrap.pack(fill="both", expand=True, padx=6, pady=(0, 6))
                else:
                    if operation_medical_devices_wrap.winfo_manager():
                        operation_medical_devices_wrap.pack_forget()
            except Exception:
                pass

        operation_anesthesiologist_row = getattr(self, "operation_anesthesiologist_row", None)
        if operation_anesthesiologist_row is not None:
            try:
                if is_operation:
                    if not operation_anesthesiologist_row.winfo_manager():
                        operation_anesthesiologist_row.pack(fill="x", padx=6, pady=(6, 0))
                else:
                    if operation_anesthesiologist_row.winfo_manager():
                        operation_anesthesiologist_row.pack_forget()
            except Exception:
                pass

        operation_assistant_row = getattr(self, "operation_assistant_row", None)
        if operation_assistant_row is not None:
            try:
                if is_operation:
                    if not operation_assistant_row.winfo_manager():
                        operation_assistant_row.pack(fill="x", padx=6, pady=(6, 0))
                else:
                    if operation_assistant_row.winfo_manager():
                        operation_assistant_row.pack_forget()
            except Exception:
                pass

        hint_label = getattr(self, "conclusion_dragdrop_hint_label", None)
        if hint_label is not None:
            try:
                if is_operation:
                    if hint_label.winfo_manager():
                        hint_label.pack_forget()
                else:
                    if not hint_label.winfo_manager():
                        hint_label.pack(anchor="w", pady=(4, 0))
            except Exception:
                pass

        if not is_operation:
            bind_dragdrop = getattr(self, "bind_conclusion_dragdrop", None)
            if callable(bind_dragdrop):
                try:
                    bind_dragdrop()
                except Exception:
                    pass

        refresh_dragdrop = getattr(self, "_on_conclusion_dragdrop_setting_changed", None)
        if callable(refresh_dragdrop):
            try:
                refresh_dragdrop()
            except Exception:
                pass

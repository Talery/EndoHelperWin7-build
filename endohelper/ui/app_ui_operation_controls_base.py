import os


class AppUIOperationControlsBaseMixin:
    def _is_operation_mode_active(self) -> bool:
        get_mode_kind = getattr(self, "_get_mode_kind", None)
        if callable(get_mode_kind):
            try:
                return str(get_mode_kind() or "").strip().lower() == "operation"
            except Exception:
                return False
        return False

    def _operation_bases_path(self) -> str:
        texts_dir = ""
        try:
            texts_dir = str(self.texts_dir_var.get() or "").strip()
        except Exception:
            texts_dir = ""
        if not texts_dir:
            return ""
        return os.path.join(texts_dir, "operation_bases.json")

    def _apply_operation_bases_to_controls(self, payload) -> None:
        items = list(getattr(payload, "items", []) or [])
        titles = []
        mapping = {}
        for item in items:
            title = str(getattr(item, "title", "") or "").strip()
            if not title:
                continue
            titles.append(title)
            mapping[title] = item
        self._operation_bases_payload = payload
        self._operation_bases_by_title = mapping

        combo = getattr(self, "cmb_operation_base", None)
        if combo is not None:
            try:
                combo.configure(values=titles)
            except Exception:
                pass

        current = ""
        try:
            current = str(self.operation_base_var.get() or "").strip()
        except Exception:
            current = ""
        if current not in mapping:
            preferred = str(getattr(payload, "default_base", "") or "").strip()
            if preferred in mapping:
                current = preferred
            elif titles:
                current = titles[0]
            else:
                current = ""
        try:
            self.operation_base_var.set(current)
        except Exception:
            pass

    def refresh_operation_bases(self) -> None:
        from endohelper.core.services.operation_service import load_operation_bases

        path = self._operation_bases_path()
        payload = load_operation_bases(path) if path else load_operation_bases("")
        self._apply_operation_bases_to_controls(payload)

    def _set_operation_text_editor_value(self, value: str) -> None:
        txt = getattr(self, "txt_conclusion", None)
        if txt is None:
            return
        setter = getattr(self, "_set_text", None)
        if callable(setter):
            try:
                setter(txt, value)
                return
            except Exception:
                pass
        try:
            txt.delete("1.0", "end")
            txt.insert("1.0", value or "")
        except Exception:
            pass

    def _get_operation_text_editor_value(self) -> str:
        txt = getattr(self, "txt_conclusion", None)
        if txt is None:
            return ""
        getter = getattr(self, "_get_text", None)
        if callable(getter):
            try:
                return str(getter(txt) or "")
            except Exception:
                pass
        try:
            return str(txt.get("1.0", "end") or "").rstrip()
        except Exception:
            return ""

    def _set_operation_course_editor_value(self, value: str) -> None:
        txt = getattr(self, "txt_operation_course", None)
        if txt is None:
            return
        setter = getattr(self, "_set_text", None)
        if callable(setter):
            try:
                setter(txt, value)
                return
            except Exception:
                pass
        try:
            txt.delete("1.0", "end")
            txt.insert("1.0", value or "")
        except Exception:
            pass

    def _get_operation_course_editor_value(self) -> str:
        txt = getattr(self, "txt_operation_course", None)
        if txt is None:
            return ""
        getter = getattr(self, "_get_text", None)
        if callable(getter):
            try:
                return str(getter(txt) or "")
            except Exception:
                pass
        try:
            return str(txt.get("1.0", "end") or "").rstrip()
        except Exception:
            return ""

    def _set_operation_medical_devices_editor_value(self, value: str) -> None:
        txt = getattr(self, "txt_operation_medical_devices", None)
        if txt is None:
            return
        setter = getattr(self, "_set_text", None)
        if callable(setter):
            try:
                setter(txt, value)
                return
            except Exception:
                pass
        try:
            txt.delete("1.0", "end")
            txt.insert("1.0", value or "")
        except Exception:
            pass

    def _get_operation_medical_devices_editor_value(self) -> str:
        txt = getattr(self, "txt_operation_medical_devices", None)
        if txt is None:
            return ""
        getter = getattr(self, "_get_text", None)
        if callable(getter):
            try:
                return str(getter(txt) or "")
            except Exception:
                pass
        try:
            return str(txt.get("1.0", "end") or "").rstrip()
        except Exception:
            return ""

    @staticmethod
    def _normalize_operation_time_input(value: str) -> str:
        text = str(value or "").strip()
        if not text:
            return ""
        if ":" in text:
            left, right = text.split(":", 1)
            left_digits = "".join(ch for ch in left if ch.isdigit())[:2]
            right_digits = "".join(ch for ch in right if ch.isdigit())[:2]
            if right_digits:
                return f"{left_digits}:{right_digits}"
            return left_digits
        digits = "".join(ch for ch in text if ch.isdigit())
        if len(digits) >= 4:
            return f"{digits[:2]}:{digits[2:4]}"
        return digits

    def _autoformat_operation_time_var(self, var_name: str, widget=None) -> None:
        if bool(getattr(self, "_operation_time_autofmt_guard", False)):
            return
        var = getattr(self, var_name, None)
        if var is None or not hasattr(var, "get") or not hasattr(var, "set"):
            return
        try:
            current = str(var.get() or "")
        except Exception:
            return
        formatted = AppUIOperationControlsBaseMixin._normalize_operation_time_input(current)
        if formatted == current:
            return
        try:
            self._operation_time_autofmt_guard = True
            var.set(formatted)
        except Exception:
            return
        finally:
            self._operation_time_autofmt_guard = False
        if widget is not None and hasattr(widget, "icursor"):
            try:
                widget.icursor("end")
            except Exception:
                pass

    def _sync_operation_description_from_selected_base(self, *, force: bool = False) -> None:
        if not self._is_operation_mode_active():
            return
        selected_title = ""
        try:
            selected_title = str(self.operation_base_var.get() or "").strip()
        except Exception:
            selected_title = ""
        selected = self.get_selected_operation_base()
        description = str(getattr(selected, "operation_description", "") or "").strip()
        course = str(getattr(selected, "operation_course", "") or "").strip()
        medical_devices = str(getattr(selected, "medical_devices", "") or "").strip()
        if not description and isinstance(selected, dict):
            description = str(selected.get("operation_description", "") or "").strip()
        if not course and isinstance(selected, dict):
            course = str(selected.get("operation_course", "") or "").strip()
        if not medical_devices and isinstance(selected, dict):
            medical_devices = str(selected.get("medical_devices", "") or "").strip()
        current_text = self._get_operation_text_editor_value()
        current_course = ""
        current_medical_devices = ""
        get_course_text = getattr(self, "_get_operation_course_editor_value", None)
        if callable(get_course_text):
            try:
                current_course = str(get_course_text() or "")
            except Exception:
                current_course = ""
        get_medical_devices_text = getattr(self, "_get_operation_medical_devices_editor_value", None)
        if callable(get_medical_devices_text):
            try:
                current_medical_devices = str(get_medical_devices_text() or "")
            except Exception:
                current_medical_devices = ""
        last_title = str(getattr(self, "_operation_description_base_title", "") or "").strip()
        base_changed = bool(selected_title) and selected_title != last_title
        if not force and not base_changed and (
            current_text.strip() or current_course.strip() or current_medical_devices.strip()
        ):
            return
        self._set_operation_text_editor_value(description)
        set_course_text = getattr(self, "_set_operation_course_editor_value", None)
        if callable(set_course_text):
            try:
                set_course_text(course)
            except Exception:
                pass
        set_medical_devices_text = getattr(self, "_set_operation_medical_devices_editor_value", None)
        if callable(set_medical_devices_text):
            try:
                set_medical_devices_text(medical_devices)
            except Exception:
                pass
        try:
            self._operation_description_base_title = selected_title
        except Exception:
            pass

    def _on_operation_base_changed(self, _event=None) -> None:
        self._sync_operation_description_from_selected_base(force=True)

    def get_selected_operation_base(self):
        title = ""
        try:
            title = str(self.operation_base_var.get() or "").strip()
        except Exception:
            title = ""
        by_title = getattr(self, "_operation_bases_by_title", {}) or {}
        if title in by_title:
            return by_title.get(title)
        payload = getattr(self, "_operation_bases_payload", None)
        for item in list(getattr(payload, "items", []) or []):
            item_title = str(getattr(item, "title", "") or "").strip()
            if item_title:
                return item
        return None

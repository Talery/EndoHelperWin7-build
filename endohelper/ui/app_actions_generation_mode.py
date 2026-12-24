import os
from copy import deepcopy
from typing import Optional, Tuple


class AppActionsGenerationModeMixin:
    def _active_mode_kind(self) -> str:
        get_profile = getattr(self, "_get_active_profile_spec", None)
        if callable(get_profile):
            try:
                spec = get_profile()
                mode = str(getattr(spec, "mode_kind", "endoscopy") or "").strip().lower()
                if mode in {"operation", "endoscopy"}:
                    return mode
            except Exception:
                pass
        return "endoscopy"

    def _is_operation_mode(self) -> bool:
        return self._active_mode_kind() == "operation"

    def _next_available_output_path(self, out_path: str) -> str:
        module = self._app_actions_module()
        candidate = self._normalize(out_path)
        if not module.os.path.exists(candidate):
            return candidate
        stem, ext = module.os.path.splitext(candidate)
        for idx in range(2, 10000):
            probe = f"{stem} ({idx}){ext}"
            if not module.os.path.exists(probe):
                return probe
        return candidate

    def _suggest_default_filename(self, study_no: str, template_path: str) -> str:
        module = self._app_actions_module()
        number = str(study_no or "").strip() or "new"
        ext = os.path.splitext(template_path or "")[1].lower() or ".docx"
        fio = str(getattr(self, "_study_lookup_last_fio", "") or "").strip()
        lookup_worker = self._resolve_study_lookup_worker()
        if lookup_worker is not None:
            key = getattr(self, "_study_lookup_last_key", None)
            if not key or key[1] != number:
                fio = ""
        elif not fio:
            table_ctx = {}
            context_getter = getattr(self, "_resolve_study_table_context", None)
            if callable(context_getter):
                try:
                    table_ctx = context_getter() or {}
                except Exception:
                    table_ctx = {}
            excel_path = self._normalize(str((table_ctx or {}).get("excel_path", "") or "").strip())
            if excel_path and number and module.os.path.exists(excel_path):
                try:
                    sheet_name = str((table_ctx or {}).get("sheet_name", "") or "").strip()
                    use_active = bool((table_ctx or {}).get("use_active_sheet", False))
                    study = module.lookup_study_row(
                        excel_path=excel_path,
                        study_no=number,
                        sheet_name=sheet_name,
                        use_active_sheet=use_active,
                        column_map=(table_ctx or {}).get("column_mapping", None),
                        column_cells=(table_ctx or {}).get("column_start_cells", None),
                    )
                    fio = str(getattr(study, "fio", "") or "").strip()
                    if fio:
                        self._study_lookup_last_fio = fio
                except Exception:
                    fio = ""
        if self._is_operation_mode():
            try:
                from endohelper.core.services.operation_service import resolve_operation_default_filename

                operation_protocol_no = str(self.operation_protocol_no_var.get() or "").strip()
                if operation_protocol_no:
                    return resolve_operation_default_filename(
                        patient_name=fio or "Протокол",
                        operation_protocol_no=operation_protocol_no,
                        template_ext=ext,
                    )
            except Exception:
                pass
        if fio:
            return f"{fio} №{number}{ext}"
        return f"Протокол №{number}{ext}"

    def _capture_operation(self, study_no: str) -> Optional[dict]:
        if not self._is_operation_mode():
            return None
        get_base = getattr(self, "get_selected_operation_base", None)
        selected_base = get_base() if callable(get_base) else None
        description_override = ""
        get_description = getattr(self, "protocol_get_conclusion_text", None)
        if callable(get_description):
            try:
                description_override = str(get_description() or "").strip()
            except Exception:
                description_override = ""

        course_override = ""
        get_operation_course = getattr(self, "protocol_get_operation_course_text", None)
        if callable(get_operation_course):
            try:
                course_override = str(get_operation_course() or "").strip()
            except Exception:
                course_override = ""
        if not course_override:
            get_course_fallback = getattr(self, "_get_operation_course_editor_value", None)
            if callable(get_course_fallback):
                try:
                    course_override = str(get_course_fallback() or "").strip()
                except Exception:
                    course_override = ""
        medical_devices_override = ""
        get_operation_medical_devices = getattr(self, "protocol_get_operation_medical_devices_text", None)
        if callable(get_operation_medical_devices):
            try:
                medical_devices_override = str(get_operation_medical_devices() or "").strip()
            except Exception:
                medical_devices_override = ""
        if not medical_devices_override:
            get_medical_devices_fallback = getattr(self, "_get_operation_medical_devices_editor_value", None)
            if callable(get_medical_devices_fallback):
                try:
                    medical_devices_override = str(get_medical_devices_fallback() or "").strip()
                except Exception:
                    medical_devices_override = ""

        return {
            "operation_protocol_no": str(self.operation_protocol_no_var.get() or "").strip(),
            "study_no": str(study_no or "").strip(),
            "start_time": str(self.operation_start_time_var.get() or "").strip(),
            "end_time": str(self.operation_end_time_var.get() or "").strip(),
            "anesthesiologist": str(self.operation_anesthesiologist_var.get() or "").strip(),
            "assistant": str(getattr(getattr(self, "operation_assistant_var", None), "get", lambda: "")() or "").strip(),
            "base": deepcopy(selected_base),
            "operation_description": description_override,
            "operation_course": course_override,
            "operation_medical_devices": medical_devices_override,
        }

    @staticmethod
    def _prepare_fields_for_output(
        *, fields: dict, template_path: str, default_filename: str, operation: Optional[dict],
    ) -> Tuple[dict, str]:
        prepared = dict(fields or {})
        resolved_filename = str(default_filename or "").strip()
        if operation is None:
            return prepared, resolved_filename

        from endohelper.core.services.operation_service import (
            build_operation_fields,
            resolve_operation_default_filename,
        )

        payload = dict(operation)
        for key, field in (
            ("operation_description", "ConclusionText"),
            ("operation_course", "OperationCourse"),
            ("operation_medical_devices", "OperationMedicalDevices"),
        ):
            if not payload[key]:
                payload[key] = prepared.get(field, "")
        prepared = build_operation_fields(prepared, payload)

        ext = os.path.splitext(resolved_filename or template_path or "")[1].lower() or ".docx"
        resolved_filename = resolve_operation_default_filename(
            patient_name=prepared.get("PatientName", ""),
            operation_protocol_no=prepared.get("OperationProtocolNum", ""),
            template_ext=ext,
        )
        return prepared, resolved_filename

from __future__ import annotations

import os
from typing import Any, NamedTuple, Optional, Tuple

from endohelper.ui.app_actions_generation_mode import AppActionsGenerationModeMixin


class _GenerationRequestContext(NamedTuple):
    request: Any
    template_path: str
    study_no: str


class AppActionsGenerationPrepareMixin(AppActionsGenerationModeMixin):
    def _build_generation_request_context(
        self,
        for_preview: bool,
        *,
        template_var_name: str = "template_path_var",
        template_error_label: str = "шаблон протокола",
    ) -> Optional[_GenerationRequestContext]:
        module = self._app_actions_module()
        try:
            table_ctx = self._resolve_study_table_context()
        except ValueError as exc:
            self.log_err(str(exc))
            return None
        validated = self._validate_inputs(
            table_ctx=table_ctx,
            template_var_name=template_var_name,
            template_error_label=template_error_label,
        )
        if not validated:
            return None
        excel_path, template_path, study_no = validated

        try:
            protocol_texts = self.collect_protocol_texts()
        except Exception:
            protocol_texts = {}
        expand_protocol_texts = getattr(self, "_expand_protocol_texts_for_profile", None)
        if callable(expand_protocol_texts):
            try:
                protocol_texts = expand_protocol_texts(protocol_texts)
            except Exception:
                pass

        sheet_name = str(table_ctx.get("sheet_name", "") or "").strip()
        use_active = bool(table_ctx.get("use_active_sheet", False))
        ignore_empty = bool(self.ignore_empty_var.get()) if hasattr(self, "ignore_empty_var") else False
        output_dir = self._resolve_output_dir(for_preview)
        replacements = self._load_replacements_safe()

        for line in module.build_prepare_generation_log_lines(
            excel_path=excel_path,
            template_path=template_path,
            study_no=study_no,
            sheet_name=sheet_name,
            use_active_sheet=use_active,
        ):
            self.log_info(line)

        request = module.build_generation_request(
            excel_path=excel_path,
            template_path=template_path,
            study_no=study_no,
            output_dir=output_dir,
            ignore_empty=ignore_empty,
            replacements=replacements,
            protocol_texts=protocol_texts,
            sheet_name=sheet_name,
            use_active_sheet=use_active,
            column_map=table_ctx.get("column_mapping", None),
            column_cells=table_ctx.get("column_start_cells", None),
        )
        return _GenerationRequestContext(
            request=request,
            template_path=template_path,
            study_no=study_no,
        )

    def _build_generation_snapshot(self, for_preview: bool, **kwargs):
        context = self._build_generation_request_context(for_preview, **kwargs)
        if context is None:
            return None
        key = getattr(self, "_study_lookup_last_key", None)
        patient = getattr(self, "_study_lookup_last_fio", "") if key and key[1] == context.study_no else ""
        try:
            operation = self._capture_operation(context.study_no)
        except (ValueError, RuntimeError, OSError) as exc:
            self.log_err(f"Ошибка подготовки полей операции: {exc}")
            return None
        return {
            "operation": operation,
            "patient": patient,
            "birth": getattr(self, "_study_lookup_birth", "") if patient else "",
            "request": context.request,
            "template_path": context.template_path,
            "study_no": context.study_no,
        }

    def _prepare_snapshot_fields(self, snapshot: dict) -> dict:
        result = self._app_actions_module().prepare_generation(snapshot["request"])
        for key, field in (("patient", "PatientName"), ("birth", "BirthDate")):
            if snapshot.get(key) and snapshot[key] != str(result.fields.get(field, "")).strip():
                raise ValueError("Пациент в таблице изменился. Повторите поиск по номеру исследования.")
        fields, _ = self._prepare_fields_for_output(
            fields=result.fields,
            template_path=snapshot["template_path"],
            default_filename=result.default_filename,
            operation=snapshot.get("operation"),
        )
        return fields

    def _normalize(self, path: str) -> str:
        # Normalize path using shared helper when available.
        try:
            from endohelper.ui.app_utils import normalize_path

            return normalize_path(path)
        except Exception:
            return path

    def _validate_inputs(
        self,
        *,
        table_ctx: Optional[dict] = None,
        template_var_name: str = "template_path_var",
        template_error_label: str = "шаблон протокола",
    ) -> Optional[Tuple[str, str, str]]:
        module = self._app_actions_module()
        if table_ctx is None:
            try:
                table_ctx = self._resolve_study_table_context()
            except ValueError as exc:
                self.log_err(str(exc))
                return None
        excel_path = table_ctx["excel_path"]
        template_var = getattr(self, template_var_name, None)
        template_raw = template_var.get() if hasattr(template_var, "get") else template_var
        template_path = self._normalize(str(template_raw or "").strip())
        study_no = str((self.study_no_var.get() if hasattr(self, "study_no_var") else "") or "").strip()
        label = str(template_error_label or "шаблон").strip()
        capitalized_label = label[:1].upper() + label[1:] if label else "Шаблон"

        try:
            if not excel_path:
                raise ValueError("Не выбрана таблица")
            if not module.os.path.exists(excel_path):
                raise FileNotFoundError(f"Таблица не найдена: {excel_path}")
            if not template_path:
                raise ValueError(f"Не выбран {label}")
            if not module.os.path.exists(template_path):
                raise FileNotFoundError(f"{capitalized_label} не найден: {template_path}")
            if not study_no:
                raise ValueError("Не указан № исследования")
        except Exception as e:
            self.log_err(str(e))
            if not excel_path or not study_no:
                self.focus_study_no()
            return None

        return excel_path, template_path, study_no

    def _resolve_output_dir(self, for_preview: bool) -> str:
        module = self._app_actions_module()
        return module.resolve_generation_output_dir(
            for_preview=for_preview,
            preferred_dir=self.default_save_dir_var.get(),
            temp_dir=module.tempfile.gettempdir(),
            fallback_dir=module.os.getcwd(),
            is_dir=module.os.path.isdir,
        )

    def _get_file_fingerprint(self, path: str):
        module = self._app_actions_module()
        try:
            stat = module.os.stat(path)
            mtime_ns = getattr(stat, "st_mtime_ns", int(stat.st_mtime * 1_000_000_000))
            return path, mtime_ns, stat.st_size
        except OSError:
            return path, None, None

    def _load_replacements_safe(self):
        try:
            from endohelper.config.replacements_store import REPLACEMENTS_FILE, load_replacements

            path = ""
            get_path = getattr(self, "_get_replacements_path", None)
            if callable(get_path):
                path = get_path() or ""
            if not path:
                path = os.path.abspath(REPLACEMENTS_FILE)
            else:
                path = os.path.abspath(path)
            fingerprint = self._get_file_fingerprint(path)
            cached_value = getattr(self, "_replacements_cache_value", None)
            cached_fingerprint = getattr(self, "_replacements_cache_fingerprint", None)
            if (
                isinstance(cached_value, tuple)
                and len(cached_value) == 3
                and cached_fingerprint == fingerprint
            ):
                return tuple(dict(part or {}) for part in cached_value)

            device_map, doctor_map, nurse_map = load_replacements(path)
            cached_tuple = (
                dict(device_map or {}),
                dict(doctor_map or {}),
                dict(nurse_map or {}),
            )
            self._replacements_cache_value = cached_tuple
            self._replacements_cache_fingerprint = self._get_file_fingerprint(path)
            return tuple(dict(part) for part in cached_tuple)
        except Exception as e:
            self._replacements_cache_value = None
            self._replacements_cache_fingerprint = None
            self.log_err(f"Не удалось загрузить replacements (замены будут отключены): {e}")
            return None

    def _prepare_payload(self, for_preview: bool, **kwargs):
        module = self._app_actions_module()
        context = self._build_generation_request_context(for_preview, **kwargs)
        if context is None:
            return None

        try:
            result = module.prepare_generation(context.request)
        except Exception as e:
            self.log_err(f"Ошибка подготовки полей: {e}")
            return None

        try:
            fields, default_filename = self._prepare_fields_for_output(
                fields=result.fields,
                operation=self._capture_operation(context.study_no),
                template_path=context.template_path,
                default_filename=result.default_filename,
            )
        except Exception as e:
            self.log_err(f"Ошибка подготовки полей операции: {e}")
            return None

        for line in module.build_replacements_applied_log_lines(fields):
            self.log_info(line)

        return module.PreparedPayload(fields=fields, default_filename=default_filename)

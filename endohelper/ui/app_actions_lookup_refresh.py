import os

from endohelper.engines.sheet_base import StudySelectionError


class AppActionsLookupRefreshMixin:
    def _resolve_study_lookup_worker(self):
        return getattr(getattr(self, "services", None), "study_lookup_worker", None)

    def refresh_study_lookup(self, force: bool = False):
        self._study_lookup_job = None
        drafts = getattr(getattr(self, "_compact", None), "drafts", None)
        study_no = (self.study_no_var.get() or "").strip()
        if not study_no:
            self._cancel_pending_study_lookup()
            self._set_study_lookup_caption("Пациент: —")
            return

        context_getter = getattr(self, "_resolve_study_table_context", None)
        try:
            table_ctx = context_getter() if callable(context_getter) else {}
        except Exception as exc:
            if drafts is not None:
                drafts.source_changed()
            self._cancel_pending_study_lookup()
            self.log_err(f"Ошибка источника таблицы: {exc}")
            self._set_study_lookup_caption(f"Пациент: ошибка источника таблицы ({exc})", style="PatientError.TLabel")
            return

        table_ctx = table_ctx or {}
        excel_path = self._normalize(str(table_ctx.get("excel_path") or "").strip())
        sheet_name = str(table_ctx.get("sheet_name") or "").strip()
        use_active_sheet = bool(table_ctx.get("use_active_sheet", False))
        column_map = dict(table_ctx["column_mapping"]) if isinstance(table_ctx.get("column_mapping"), dict) else None
        column_cells = dict(table_ctx["column_start_cells"]) if isinstance(table_ctx.get("column_start_cells"), dict) else None

        request_key = self._build_study_lookup_request_key(
            excel_path, study_no, sheet_name, use_active_sheet, column_map, column_cells,
        )
        if not force and request_key == getattr(self, "_study_lookup_last_key", None):
            return

        if drafts is not None:
            drafts.source_changed()
        token = object()
        self._study_lookup_token = token
        self._study_lookup_last_key = request_key
        self._study_lookup_last_fio = ""
        self._study_lookup_birth = ""
        self._set_study_lookup_caption("Пациент: поиск…")
        source_title = str(table_ctx.get("source_title") or "").strip()

        from endohelper.ui import app_actions_lookup as lookup_module

        def _target():
            if not excel_path or not os.path.exists(excel_path):
                return None
            try:
                return lookup_module.lookup_study_row(
                    excel_path=excel_path,
                    study_no=study_no,
                    sheet_name=sheet_name,
                    use_active_sheet=use_active_sheet,
                    column_map=column_map,
                    column_cells=column_cells,
                )
            except FileNotFoundError:
                return None

        def _finish(study=None, *, error=None):
            self._study_lookup_running = False
            try:
                if self._study_lookup_token is not token:
                    return
                if isinstance(error, StudySelectionError):
                    self.log_err(str(error))
                    self._set_study_lookup_caption(str(error), style="PatientError.TLabel")
                elif error is not None:
                    self.log_err("Пациент не найден в таблице.")
                    self._set_study_lookup_caption(
                        f"Пациент: не найден для № {study_no}", style="PatientError.TLabel",
                    )
                elif study is None:
                    message = f"Источник таблицы «{source_title}»: файл не найден." if source_title else (
                        "Не выбран файл таблицы для поиска пациента."
                    )
                    self.log_err(message)
                    self._set_study_lookup_caption(
                        f"Пациент: укажите доступную таблицу для № {study_no}", style="PatientError.TLabel",
                    )
                else:
                    self._study_lookup_birth = str(getattr(study, "birth", "") or "").strip()
                    self._study_lookup_last_fio = str(getattr(study, "fio", "") or "").strip()
                    self._set_study_lookup_caption(
                        lookup_module.format_study_lookup_caption(study), style="PatientFound.TLabel",
                    )
                    if drafts is not None:
                        drafts.found(excel_path, study_no, sheet_name, use_active_sheet,
                                     self._study_lookup_last_fio, self._study_lookup_birth)
            finally:
                self._start_pending_study_lookup()

        self._study_lookup_pending = (_target, _finish)
        self._start_pending_study_lookup()

    def _start_pending_study_lookup(self):
        pending = getattr(self, "_study_lookup_pending", None)
        if pending is None or getattr(self, "_study_lookup_running", False):
            return
        self._study_lookup_pending = None
        self._study_lookup_running = True
        target, finish = pending
        worker = self._resolve_study_lookup_worker()
        if worker is not None:
            worker.submit("study_lookup", target, finish, lambda exc: finish(error=exc))
            return
        try:
            study = target()
        except Exception as exc:
            finish(error=exc)
        else:
            finish(study)

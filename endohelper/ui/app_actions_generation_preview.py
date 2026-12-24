import os
from time import perf_counter

from endohelper.ui.app_actions_generation_internal import AppActionsGenerationInternalMixin


class AppActionsGenerationPreviewMixin(AppActionsGenerationInternalMixin):
    _word_preview_extensions = (".doc", ".docx", ".docm", ".dotx", ".dotm")

    @staticmethod
    def _app_actions_module():
        from endohelper.ui import app_actions as app_actions_module

        return app_actions_module

    def _word_preview_service_for(self, template_path):
        ext = os.path.splitext(str(template_path or ""))[1].lower()
        if ext not in self._word_preview_extensions:
            return None
        services = getattr(self, "services", None)
        service = getattr(services, "word_preview_process", None) if services is not None else None
        if service is None or not callable(getattr(service, "preview", None)):
            return None
        return service

    def preview(self):
        if getattr(self, "_busy_op_name", None):
            return
        module = self._app_actions_module()
        if not self._has_background_worker():
            self._preview_sync()
            return

        snapshot = self._build_generation_snapshot(for_preview=True)
        if not snapshot:
            return
        preview_service = self._word_preview_service_for(snapshot.get("template_path", ""))

        self.log_info("Открываю предпросмотр (документ не будет сохранён автоматически)…")

        def _target():
            started = perf_counter()
            fields = self._prepare_snapshot_fields(snapshot)
            prepared = perf_counter()
            if preview_service is not None:
                preview_service.preview(snapshot["template_path"], fields)
            else:
                module.preview_template_document(snapshot["template_path"], fields)
            self._logger.info(
                "[preview] prepare_ms=%.0f open_ms=%.0f",
                (prepared - started) * 1000,
                (perf_counter() - prepared) * 1000,
            )
            return fields

        def _on_success(fields):
            for line in module.build_replacements_applied_log_lines(fields):
                self.log_info(line)
            self.log_ok("Предпросмотр открыт.")

        def _on_error(exc):
            if isinstance(exc, ImportError):
                self.log_err(f"Не удалось импортировать preview_template_word: {exc}")
                return
            self.log_err(f"Ошибка предпросмотра: {exc}")

        self._run_background("preview", _target, _on_success, _on_error)

    def print_last(self):
        if getattr(self, "_busy_op_name", None):
            return
        compact = getattr(self, "_compact", None)
        if compact is not None and not compact.review.run("Печатать"):
            return
        module = self._app_actions_module()
        if not self._has_background_worker():
            self._print_last_sync()
            return

        snapshot = self._build_generation_snapshot(for_preview=True)
        if not snapshot:
            return

        def _target():
            fields = self._prepare_snapshot_fields(snapshot)

            return module.print_template_with_dialog(snapshot["template_path"], fields)

        def _on_success(dialog_requested):
            self._report_print_result(dialog_requested)

        def _on_error(exc):
            self.log_err(f"Не удалось открыть печать: {exc}")

        self._run_background("print", _target, _on_success, _on_error)

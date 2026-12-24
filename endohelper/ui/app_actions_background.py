from typing import Optional


class AppActionsBackgroundMixin:
    def _resolve_background_worker(self):
        services = getattr(self, "services", None)
        if services is not None:
            worker = getattr(services, "background_worker", None)
            if worker is not None:
                return worker
        return getattr(self, "background_worker", None)

    def _has_background_worker(self) -> bool:
        worker = self._resolve_background_worker()
        return worker is not None and hasattr(worker, "submit")

    def _set_busy_state(self, enabled: bool, op_name: str = "", op_id: Optional[int] = None) -> None:
        self._busy_op_name = op_name if enabled else None
        self._busy_op_id = op_id if enabled else None
        self._logger.info("[ui.busy] %s op_id=%s", "on" if enabled else "off", op_id)

        for attr in ("btn_generate", "btn_consent", "btn_preview", "btn_print"):
            widget = getattr(self, attr, None)
            if widget is None:
                continue
            try:
                widget.configure(state=("disabled" if enabled else "normal"))
            except Exception:
                pass

        progress = getattr(self, "run_progress", None)
        if progress is not None:
            try:
                if enabled:
                    try:
                        progress.start()
                    except TypeError:
                        progress.start(9)
                else:
                    progress.stop()
            except Exception:
                pass

    def _run_background(self, op_name: str, target, on_success, on_error) -> None:
        if getattr(self, "_busy_op_name", None):
            return
        worker = self._resolve_background_worker()
        if worker is None or not hasattr(worker, "submit"):
            self._set_busy_state(True, op_name=op_name, op_id=0)
            try:
                result = target()
            except Exception as exc:
                self._set_busy_state(False, op_name=op_name, op_id=0)
                on_error(exc)
                return
            self._set_busy_state(False, op_name=op_name, op_id=0)
            on_success(result)
            return

        op_id = None

        def _safe_success(result):
            if getattr(self, "_busy_op_id", op_id) != op_id:
                return
            self._set_busy_state(False, op_name=op_name, op_id=op_id)
            on_success(result)

        def _safe_error(exc):
            if getattr(self, "_busy_op_id", op_id) != op_id:
                return
            self._set_busy_state(False, op_name=op_name, op_id=op_id)
            on_error(exc)

        op_id = worker.submit(op_name, target, _safe_success, _safe_error)
        self._set_busy_state(True, op_name=op_name, op_id=op_id)

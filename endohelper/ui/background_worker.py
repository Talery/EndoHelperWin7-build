from __future__ import annotations

import itertools
import logging
import queue
import threading
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass
class WorkerJob:
    op_id: int
    op_name: str
    target: Callable[[], object]
    on_success: Callable[[object], None]
    on_error: Callable[[Exception], None]


class UiBackgroundWorker:
    def __init__(
        self,
        ui_after: Callable[[int, Callable[[], None]], object],
        logger: Optional[logging.Logger] = None,
        *,
        on_stop: Optional[Callable[[], None]] = None,
    ):
        self._ui_after = ui_after
        self._logger = logger or logging.getLogger(__name__)
        self._on_stop = on_stop
        self._jobs: "queue.Queue[WorkerJob | None]" = queue.Queue()
        self._counter = itertools.count(1)
        self._thread: Optional[threading.Thread] = None
        self._running = threading.Event()

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._running.set()
        self._thread = threading.Thread(target=self._run, name="EndoHelperUiWorker", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 1.0) -> bool:
        if self._running.is_set():
            self._running.clear()
            self._jobs.put(None)
        thread = self._thread
        if thread and thread.is_alive():
            thread.join(timeout=timeout)
        return thread is None or not thread.is_alive()

    def submit(
        self,
        op_name: str,
        target: Callable[[], object],
        on_success: Callable[[object], None],
        on_error: Callable[[Exception], None],
    ) -> int:
        op_id = next(self._counter)
        self._jobs.put(
            WorkerJob(
                op_id=op_id,
                op_name=str(op_name or "unknown"),
                target=target,
                on_success=on_success,
                on_error=on_error,
            )
        )
        self._logger.info("[ui.worker] op=%s op_id=%s stage=queued", op_name, op_id)
        return op_id

    def _dispatch_ui(self, callback: Callable[[], None]) -> None:
        if not self._running.is_set():
            return

        def _deliver() -> None:
            if self._running.is_set():
                callback()

        try:
            self._ui_after(0, _deliver)
        except Exception:
            self._logger.debug("[ui.worker] stage=ui_dispatch_failed", exc_info=True)

    def _run(self) -> None:
        try:
            self._run_jobs()
        finally:
            if self._on_stop is not None:
                try:
                    self._on_stop()
                except Exception:
                    self._logger.exception("[ui.worker] stage=cleanup_failed")

    def _run_jobs(self) -> None:
        while True:
            job = self._jobs.get()
            if job is None:
                break
            if not self._running.is_set():
                continue
            self._execute(job)
            del job

    def _execute(self, job: WorkerJob) -> None:
        self._logger.info("[ui.worker] op=%s op_id=%s stage=start", job.op_name, job.op_id)
        try:
            result = job.target()
        except Exception as exc:
            self._logger.error(
                "[ui.worker] op=%s op_id=%s stage=error error=%s",
                job.op_name,
                job.op_id,
                type(exc).__name__,
            )
            self._dispatch_ui(lambda e=exc, cb=job.on_error: cb(e))
            return
        self._logger.info("[ui.worker] op=%s op_id=%s stage=done", job.op_name, job.op_id)
        self._dispatch_ui(lambda value=result, cb=job.on_success: cb(value))

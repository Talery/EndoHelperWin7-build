from __future__ import annotations

import logging
import multiprocessing
import threading
import time
from typing import Dict, Tuple

_LOGGER = logging.getLogger(__name__)
_POLL_STEP = 0.05
_JOIN_TIMEOUT = 1.0
_CLOSE_TIMEOUT = 3.0
_TIMEOUT_MESSAGE = (
    "Предпросмотр Word не завершился вовремя: результат неизвестен, "
    "автоматический повтор не выполнен."
)


class _TimedOut(Exception):
    pass


class _Cancelled(Exception):
    pass


class _Crashed(Exception):
    pass


class _ProtocolFailure(Exception):
    pass


def _safe_child_error(exc: Exception) -> str:
    if isinstance(exc, FileNotFoundError):
        return "Шаблон для предпросмотра не найден."
    if isinstance(exc, PermissionError):
        return "Закройте открытый шаблон в Word и повторите операцию."
    if isinstance(exc, RuntimeError) and str(exc).startswith("Не удалось запустить Microsoft Word"):
        return "Не удалось запустить Microsoft Word (не установлен или повреждён)."
    return "Не удалось выполнить предпросмотр Word."


def _finalize_word_child() -> None:
    try:
        from endohelper.engines import template_word_com_placeholders as module
    except Exception as exc:
        _LOGGER.warning("word preview cleanup import failed: %s", type(exc).__name__)
        return
    try:
        module.shutdown_word_cache()
    except Exception as exc:
        _LOGGER.warning("word preview shutdown failed: %s", type(exc).__name__)
    finally:
        try:
            module._cleanup_registered_preview_dirs()
        except Exception as exc:
            _LOGGER.warning("word preview cleanup failed: %s", type(exc).__name__)


def _handle_preview(conn, preview_func, message) -> bool:
    _, request_id, template_path, fields = message
    try:
        if preview_func is None:
            from endohelper.word import engine_word

            engine_word.preview_template_word(template_path, fields)
        else:
            preview_func(template_path, fields)
    except Exception as exc:
        ok = False
        error = _safe_child_error(exc)
    else:
        ok = True
        error = ""
    try:
        conn.send(("result", request_id, ok, error))
    except (BrokenPipeError, OSError):
        return False
    return True


def _child_main(conn, preview_func=None) -> None:
    graceful_close_id = None
    try:
        try:
            conn.send(("ready",))
        except (BrokenPipeError, OSError):
            return
        while True:
            try:
                message = conn.recv()
            except (EOFError, OSError):
                return
            if not isinstance(message, tuple) or not message:
                del message
                return
            kind = message[0]
            if kind == "preview" and len(message) == 4:
                keep_running = _handle_preview(conn, preview_func, message)
                del message
                if not keep_running:
                    return
                continue
            if kind == "close" and len(message) == 2:
                graceful_close_id = message[1]
            del message
            return
    finally:
        _finalize_word_child()
        if graceful_close_id is not None:
            try:
                conn.send(("closed", graceful_close_id))
            except (BrokenPipeError, OSError):
                pass
        try:
            conn.close()
        except OSError:
            pass


def _is_expected_response(message, kind: str, request_id) -> bool:
    if not isinstance(message, tuple) or not message or message[0] != kind:
        return False
    if kind == "ready":
        return len(message) == 1
    if kind == "result":
        return (
            len(message) == 4
            and message[1] == request_id
            and isinstance(message[2], bool)
            and isinstance(message[3], str)
        )
    if kind == "closed":
        return len(message) == 2 and message[1] == request_id
    return False


class WordPreviewProcess:
    """Предпросмотр Word в отдельном процессе.

    preview() и close() вызываются последовательно из одного фонового потока.
    cancel() вызывается из UI при завершении приложения и только ставит событие.
    """

    def __init__(self, timeout: float = 30.0, _preview_func=None):
        self._timeout = float(timeout)
        self._preview_func = _preview_func
        self._cancel = threading.Event()
        self._proc = None
        self._conn = None
        self._ready = False
        self._request_id = 0

    def preview(self, template_path: str, fields: Dict[str, str]) -> None:
        deadline = time.monotonic() + self._timeout
        try:
            if self._cancel.is_set():
                raise _Cancelled()
            self._ensure_ready(deadline)
            self._request_id += 1
            request_id = self._request_id
            self._send(("preview", request_id, template_path, fields))
            message = self._wait_response("result", request_id, deadline)
            if not message[2]:
                raise RuntimeError(message[3] or "Не удалось выполнить предпросмотр Word.")
        except _TimedOut:
            self._reset_process()
            raise TimeoutError(_TIMEOUT_MESSAGE) from None
        except _Cancelled:
            self._reset_process()
            raise RuntimeError("Предпросмотр Word отменён.") from None
        except _Crashed:
            self._reset_process()
            raise RuntimeError("Процесс предпросмотра Word неожиданно завершился.") from None
        except _ProtocolFailure:
            self._reset_process()
            raise RuntimeError("Нарушена связь с процессом предпросмотра Word.") from None

    def cancel(self) -> None:
        self._cancel.set()

    def close(self) -> None:
        closed = False
        try:
            if self._conn is None or self._proc is None:
                return
            if not self._ready or not self._proc.is_alive():
                return
            deadline = time.monotonic() + min(self._timeout, _CLOSE_TIMEOUT)
            self._request_id += 1
            request_id = self._request_id
            self._send(("close", request_id))
            self._wait_response("closed", request_id, deadline, respect_cancel=False)
            closed = True
        except (_TimedOut, _Cancelled, _Crashed, _ProtocolFailure):
            closed = False
        finally:
            self._reset_process(wait=0.5 if closed else 0.0)

    def _ensure_ready(self, deadline: float) -> None:
        if self._proc is not None and self._conn is not None and self._ready:
            if self._proc.is_alive():
                return
            self._reset_process()
        elif self._proc is not None or self._conn is not None:
            self._reset_process()
        self._start_process()
        self._wait_response("ready", None, deadline)
        self._ready = True

    def _start_process(self) -> None:
        ctx = multiprocessing.get_context("spawn")
        parent_conn, child_conn = ctx.Pipe(duplex=True)
        proc = ctx.Process(
            target=_child_main,
            args=(child_conn, self._preview_func),
            daemon=True,
        )
        try:
            proc.start()
        except Exception:
            try:
                parent_conn.close()
            finally:
                child_conn.close()
            raise RuntimeError("Не удалось запустить процесс предпросмотра Word.") from None
        try:
            child_conn.close()
        except OSError:
            pass
        self._conn = parent_conn
        self._proc = proc
        self._ready = False

    def _send(self, message: Tuple) -> None:
        try:
            self._conn.send(message)
        except Exception:
            raise _Crashed() from None

    def _wait_response(
        self,
        kind: str,
        request_id,
        deadline: float,
        *,
        respect_cancel: bool = True,
    ):
        while True:
            if respect_cancel and self._cancel.is_set():
                raise _Cancelled()
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise _TimedOut()
            conn = self._conn
            proc = self._proc
            if conn is None or proc is None:
                raise _Crashed()
            try:
                ready = conn.poll(min(remaining, _POLL_STEP))
            except (EOFError, OSError):
                raise _Crashed() from None
            if ready:
                try:
                    message = conn.recv()
                except (EOFError, OSError):
                    raise _Crashed() from None
                if respect_cancel and self._cancel.is_set():
                    raise _Cancelled()
                if time.monotonic() >= deadline:
                    raise _TimedOut()
                if not _is_expected_response(message, kind, request_id):
                    raise _ProtocolFailure()
                return message
            if not proc.is_alive():
                try:
                    if conn.poll(0):
                        continue
                except (EOFError, OSError):
                    pass
                raise _Crashed()

    def _reset_process(self, wait: float = 0.0) -> None:
        conn = self._conn
        proc = self._proc
        self._conn = None
        self._proc = None
        self._ready = False
        if conn is not None:
            try:
                conn.close()
            except OSError:
                pass
        if proc is None:
            return
        try:
            if proc.is_alive():
                if wait > 0:
                    proc.join(timeout=wait)
                if proc.is_alive():
                    proc.terminate()
                proc.join(timeout=_JOIN_TIMEOUT)
                if proc.is_alive():
                    proc.kill()
                    proc.join(timeout=_JOIN_TIMEOUT)
            else:
                proc.join(timeout=0)
        except (OSError, ValueError):
            pass

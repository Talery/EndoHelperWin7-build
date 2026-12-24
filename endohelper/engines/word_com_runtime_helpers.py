from __future__ import annotations

import threading
from typing import Dict, Optional

from endohelper.core.errors import ExternalDependencyError
from endohelper.engines.word_com_error_types import WORD_COM_IMPORT_ERRORS, WORD_COM_OPERATION_ERRORS


def _import_pythoncom(logger):
    try:
        import pythoncom
    except WORD_COM_IMPORT_ERRORS as exc:
        logger.error("[word_engine.import] status=fail reason=pythoncom details=%s", exc)
        raise ExternalDependencyError(
            "Word COM недоступен: pythoncom не установлен",
        ) from exc
    logger.debug("[word_engine.import] status=ok module=pythoncom")
    return pythoncom


def _import_win32com_client(logger):
    try:
        import win32com.client
    except WORD_COM_IMPORT_ERRORS as exc:
        logger.error("[word_engine.import] status=fail reason=win32com.client details=%s", exc)
        raise ExternalDependencyError(
            "Word COM недоступен: win32com.client не установлен",
        ) from exc
    logger.debug("[word_engine.import] status=ok module=win32com.client")
    return win32com.client


def _ensure_com(get_thread_state, import_pythoncom, logger) -> None:
    state = get_thread_state()
    if bool(state.get("com_inited")):
        return
    pythoncom = import_pythoncom()
    pythoncom.CoInitialize()
    state["com_inited"] = True
    logger.info("[word_engine.lifecycle] thread=%s action=init", threading.get_ident())


def _get_thread_state(thread_state_local, state_lock, state_registry: Dict[int, Dict[str, object]]) -> Dict[str, object]:
    tid = threading.get_ident()
    state = getattr(thread_state_local, "state", None)
    if not isinstance(state, dict):
        state = {"app": None, "com_inited": False, "pid": None, "tid": tid}
        thread_state_local.state = state
    with state_lock:
        state_registry[tid] = state
    return state


def _get_word_pid(app) -> Optional[int]:
    try:
        import win32process
        from pywintypes import error as Win32Error
    except WORD_COM_IMPORT_ERRORS:
        return None
    try:
        hwnd = app.Application.Hwnd
    except WORD_COM_OPERATION_ERRORS:
        hwnd = None
    try:
        if not hwnd:
            window = app.ActiveWindow
            hwnd = window.Hwnd
        if hwnd:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            return pid or None
    except WORD_COM_OPERATION_ERRORS + (Win32Error,):
        return None
    return None


def _create_word_app(import_win32com_client):
    win32_client = import_win32com_client()
    return win32_client.DispatchEx("Word.Application")


def _configure_word_app(app) -> None:
    try:
        app.Visible = False
        app.DisplayAlerts = 0
    except WORD_COM_OPERATION_ERRORS:
        pass


def _quit_word_app_with_timeout(
    app,
    tid: int,
    timeout_seconds: float,
    logger,
    terminate_process,
) -> None:
    def _on_timeout() -> None:
        logger.warning(
            "[word_engine.lifecycle] thread=%s action=quit_timeout seconds=%s",
            tid,
            timeout_seconds,
        )
        terminate_process()

    watchdog = threading.Timer(timeout_seconds, _on_timeout)
    watchdog.daemon = True
    watchdog.start()
    try:
        # The COM proxy belongs to the calling thread. The watchdog only touches the process handle.
        app.Quit(SaveChanges=0)
        logger.info("[word_engine.lifecycle] thread=%s action=quit", tid)
    except WORD_COM_OPERATION_ERRORS:
        logger.warning("[word_engine.lifecycle] action=quit_failed")
        terminate_process()
    finally:
        watchdog.cancel()
        watchdog.join()

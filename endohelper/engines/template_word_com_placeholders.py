from __future__ import annotations

import atexit
import logging
import os
import tempfile
import threading
from typing import Dict, Optional, Set, Tuple

from endohelper.core.retry import retry_call
from endohelper.engines.placeholders import normalize_fields
from endohelper.engines.template_base import TemplateEngine
from endohelper.engines.template_word_com_engine_runtime import (
    WordComPlaceholderEngineRuntimeMixin,
)
import endohelper.engines.template_word_com_paths as _word_paths
import endohelper.engines.word_com_replace_helpers as _replace
import endohelper.engines.word_com_runtime_helpers as _runtime
import endohelper.engines.word_com_ui_print_helpers as _ui
from endohelper.engines.word_com_error_types import WORD_COM_IMPORT_ERRORS, WORD_COM_OPERATION_ERRORS

_WORD_REPLACE_MAX = _replace._WORD_REPLACE_MAX
_extract_placeholders_from_text = _replace._extract_placeholders_from_text
_iter_all_replace_ranges = _replace._iter_all_replace_ranges
_iter_document_shape_ranges = _replace._iter_document_shape_ranges
_iter_header_footer_ranges = _replace._iter_header_footer_ranges
_iter_header_footer_shape_ranges = _replace._iter_header_footer_shape_ranges
_iter_shapes_text_ranges = _replace._iter_shapes_text_ranges
_replace_placeholders_in_range = _replace._replace_placeholders_in_range
_safe_execute_find_replace_bulk = _replace._safe_execute_find_replace_bulk
_safe_execute_find_replace_long = _replace._safe_execute_find_replace_long
_split_replacement_pairs = _replace._split_replacement_pairs

_PrintDialogContext = _ui._PrintDialogContext
_apply_quiet_word_ui_state = _ui._apply_quiet_word_ui_state
_capture_word_ui_state = _ui._capture_word_ui_state
_cleanup_after_print_dialog = _ui._cleanup_after_print_dialog
_close_document_quietly = _ui._close_document_quietly
_prepare_word_for_print_dialog = _ui._prepare_word_for_print_dialog
_restore_word_ui_state = _ui._restore_word_ui_state
_safe_word_get = _ui._safe_word_get
_safe_word_set = _ui._safe_word_set
_show_print_dialog_with_fallback = _ui._show_print_dialog_with_fallback
_snapshot_open_docs = _ui._snapshot_open_docs

_PREVIEW_DIR_PREFIX = "endohelper_preview_"
_PREVIEW_DIRS: Set[str] = set()
_LOGGER = logging.getLogger(__name__)


def _cleanup_preview_dir(path: str) -> None:
    _word_paths.cleanup_preview_dir(path)


def _register_preview_dir(path: str) -> None:
    _word_paths.register_preview_dir(path, _PREVIEW_DIRS)


def _cleanup_registered_preview_dirs() -> None:
    _word_paths.cleanup_registered_preview_dirs(_PREVIEW_DIRS)


def _cleanup_stale_preview_dirs(max_age_seconds: int = 7 * 24 * 60 * 60) -> None:
    _word_paths.cleanup_stale_preview_dirs(
        _PREVIEW_DIR_PREFIX,
        _PREVIEW_DIRS,
        max_age_seconds=max_age_seconds,
        logger=_LOGGER,
    )


def _word_file_format_from_ext(path: str) -> int:
    return _word_paths.word_file_format_from_ext(path)


def _is_rpc_unavailable(exc: Exception) -> bool:
    try:
        parts = [str(exc)] + [str(part) for part in getattr(exc, "args", ())]
    except (AttributeError, TypeError, ValueError):
        parts = [str(exc)]
    msg = " | ".join(parts).lower()
    return (
        ("rpc" in msg and "unavailable" in msg)
        or ("-2147023174" in msg)
        or ("800706ba" in msg)
        or ("-2147417848" in msg)
        or ("80010108" in msg)
        or ("word.application.documents" in msg)
    )


def _replace_placeholders_in_doc_range(
    rng,
    fields: Dict[str, str],
    field_keys: Set[str],
) -> None:
    text = rng.Text
    keys = _extract_placeholders_from_text(text)
    if not keys:
        return
    keys = keys.intersection(field_keys)
    if not keys:
        return
    _replace_placeholders_in_range(rng, keys, fields)


def _replace_placeholders_everywhere(doc, fields: Dict[str, str]) -> None:
    fields = normalize_fields(fields)
    if not fields:
        return
    field_keys = set(fields.keys())
    for rng in _iter_all_replace_ranges(doc):
        _replace_placeholders_in_doc_range(rng, fields, field_keys)


_SHUTDOWN_TIMEOUT_SECONDS = 5
_THREAD_STATE = threading.local()
_STATE_LOCK = threading.Lock()
_STATE_REGISTRY: Dict[int, Dict[str, object]] = {}


def _import_pythoncom():
    return _runtime._import_pythoncom(_LOGGER)


def _import_win32com_client():
    return _runtime._import_win32com_client(_LOGGER)


def _get_thread_state() -> Dict[str, object]:
    return _runtime._get_thread_state(_THREAD_STATE, _STATE_LOCK, _STATE_REGISTRY)


def _ensure_com() -> None:
    _runtime._ensure_com(_get_thread_state, _import_pythoncom, _LOGGER)


def _get_word_pid(app) -> Optional[int]:
    return _runtime._get_word_pid(app)


def _open_word_process(pid: int):
    try:
        import win32api
        from pywintypes import error as Win32Error
    except WORD_COM_IMPORT_ERRORS:
        return None
    try:
        return win32api.OpenProcess(0x0001, False, pid)  # PROCESS_TERMINATE
    except (OSError, Win32Error):
        _LOGGER.debug("Could not open Word process PID=%d", pid, exc_info=True)
        return None


def _terminate_word_process(state: Dict[str, object]) -> None:
    with _STATE_LOCK:
        if state.get("interactive"):
            _LOGGER.warning("[word_engine.lifecycle] action=retain_interactive_session")
            return
        process = state.pop("process", None)
    if process is None:
        _LOGGER.warning("[word_engine.lifecycle] action=no_process_handle")
        return
    try:
        import win32api
        from pywintypes import error as Win32Error
    except WORD_COM_IMPORT_ERRORS:
        return
    try:
        win32api.TerminateProcess(process, 1)
        _LOGGER.warning("[word_engine.lifecycle] action=terminate pid=%s", state.get("pid"))
    except (OSError, Win32Error):
        _LOGGER.debug("Word process termination failed or process already exited", exc_info=True)


def _create_word_app():
    return _runtime._create_word_app(_import_win32com_client)


def _remember_word_process(app) -> None:
    state = getattr(_THREAD_STATE, "state", None)
    if state is None or state.get("app") is not app or state.get("process") is not None:
        return
    pid = _get_word_pid(app)
    if pid:
        process = _open_word_process(pid)
        with _STATE_LOCK:
            state["pid"] = pid
            state["process"] = process
        _LOGGER.info("[word_engine.lifecycle] action=track handle=%s", process is not None)


def _get_word_app():
    state = _get_thread_state()
    _ensure_com()

    if state.get("app") is None:
        _LOGGER.info("[word_engine.lifecycle] action=start_word")
        app = _create_word_app()
        _LOGGER.info("[word_engine.lifecycle] action=word_ready")
        state["app"] = app
        _remember_word_process(app)
        _runtime._configure_word_app(app)

    return state.get("app")


def _quit_word_app_with_timeout(
    app,
    tid: int,
    state: Dict[str, object],
    timeout_seconds: float = _SHUTDOWN_TIMEOUT_SECONDS,
) -> None:
    _runtime._quit_word_app_with_timeout(
        app=app,
        tid=tid,
        timeout_seconds=timeout_seconds,
        logger=_LOGGER,
        terminate_process=lambda: _terminate_word_process(state),
    )


def _mark_interactive(app) -> None:
    state = getattr(_THREAD_STATE, "state", None)
    if state is not None and state.get("app") is app:
        state["interactive"] = True


def _remember_new_preview(app, doc, docs_before: Set[str]) -> None:
    state = getattr(_THREAD_STATE, "state", None)
    if state is None or state.get("app") is not app:
        return
    previews = state.setdefault("new_previews", {})
    # Не удерживать COM-объекты уже закрытых документов до завершения приложения.
    for name in list(previews):
        if name not in docs_before:
            del previews[name]
    if doc.Path == "":
        previews[doc.FullName] = doc


def _can_close_word(app) -> bool:
    # User documents and edited previews must remain visible for manual saving.
    try:
        docs = app.Documents
        state = getattr(_THREAD_STATE, "state", None) or {}
        new_previews = state.get("new_previews", {})
        preview_dirs = {os.path.normcase(os.path.realpath(path)) for path in _PREVIEW_DIRS}
        for index in range(1, docs.Count + 1):
            doc = docs(index)
            if not doc.Saved:
                return False
            if new_previews and doc.Path == "" and new_previews.get(doc.FullName) == doc:
                continue
            path = os.path.normcase(os.path.realpath(doc.FullName))
            if os.path.dirname(path) not in preview_dirs or not os.path.basename(path).startswith("preview."):
                return False
    except WORD_COM_OPERATION_ERRORS:
        return False
    return True


def _shutdown_state_for_thread(tid: int, state: Dict[str, object]) -> None:
    app = state.pop("app", None)
    com_inited = bool(state.get("com_inited"))
    try:
        if app is not None:
            if state.get("interactive") and not _can_close_word(app):
                _safe_word_set(app, "DisplayAlerts", -1)
                _safe_word_set(app, "Visible", True)
                _LOGGER.info("[word_engine.lifecycle] action=leave_documents_open")
            else:
                state["interactive"] = False
                _quit_word_app_with_timeout(app, tid, state)
    finally:
        state.pop("new_previews", None)
        del app
        with _STATE_LOCK:
            state.pop("process", None)
            state.update(app=None, pid=None, com_inited=False, interactive=False)
            _STATE_REGISTRY.pop(tid, None)
        if com_inited:
            try:
                _import_pythoncom().CoUninitialize()
            except WORD_COM_OPERATION_ERRORS:
                _LOGGER.debug("Word COM uninitialization failed", exc_info=True)


def shutdown_word_cache(force_all: bool = False) -> None:
    current_tid = threading.get_ident()
    if force_all:
        with _STATE_LOCK:
            items = list(_STATE_REGISTRY.items())
        for tid, state in items:
            if tid != current_tid:
                _terminate_word_process(state)

    state = getattr(_THREAD_STATE, "state", None)
    if state is not None:
        _shutdown_state_for_thread(current_tid, state)


atexit.register(_cleanup_registered_preview_dirs)
atexit.register(lambda: shutdown_word_cache(force_all=True))


def _maybe_short_path(path: str) -> str:
    return _word_paths.maybe_short_path(path)


def _shorten_out_path(path: str) -> str:
    return _word_paths.shorten_out_path(path)


def _normalize_preview_extension(template_path: str) -> str:
    return _word_paths.normalize_preview_extension(template_path)


def _prepare_preview_output_path(preview_ext: str) -> str:
    return _word_paths.prepare_preview_output_path(
        preview_ext,
        mkdtemp=tempfile.mkdtemp,
        register_preview_dir=_register_preview_dir,
        maybe_short_path=_maybe_short_path,
    )


def _prepare_fill_paths(template_path: str, out_path: str) -> Tuple[str, str]:
    return _word_paths.prepare_fill_paths(
        template_path,
        out_path,
        path_exists=os.path.exists,
        makedirs=os.makedirs,
        maybe_short_path=_maybe_short_path,
        shorten_out_path=_shorten_out_path,
    )


def _run_with_word_rpc_retry(operation):
    def _on_retry(_attempt: int, _exc: Exception) -> None:
        shutdown_word_cache()

    return retry_call(
        operation,
        should_retry=_is_rpc_unavailable,
        retries=1,
        on_retry=_on_retry,
    )


def _save_document(doc, out_path: str, fmt: int) -> None:
    _word_paths.save_document(doc, out_path, fmt)


def _run_print_dialog_once(file_path_for_word: str, context: _PrintDialogContext) -> None:
    word = _get_word_app()
    _mark_interactive(word)
    doc, old_visible, old_alerts, docs_before = _prepare_word_for_print_dialog(word, file_path_for_word)
    _remember_word_process(word)
    context.word = word
    context.doc = doc
    context.old_visible = old_visible
    context.old_alerts = old_alerts
    context.docs_before = docs_before
    _show_print_dialog_with_fallback(word)


class WordComPlaceholderEngine(WordComPlaceholderEngineRuntimeMixin, TemplateEngine):
    """Заполнение Word-шаблонов по плейсхолдерам через COM."""

    pass

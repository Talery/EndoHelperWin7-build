import copy
import logging
from logging.handlers import RotatingFileHandler


_PREVIEW_TEMPLATES = {
    "[preview] word connect_ms=%.0f load_ms=%.0f fill_ms=%.0f show_ms=%.0f": 4,
    "[preview] word copy_ms=%.0f": 1,
    "[preview] prepare_ms=%.0f open_ms=%.0f": 2,
}
_LIFECYCLE_TEMPLATES = {
    "[word_engine.lifecycle] action=terminate pid=%s": ("pid",),
    "[word_engine.lifecycle] action=track handle=%s": ("bool",),
    "[word_engine.lifecycle] action=connect mode=%s": ("mode",),
    "[word_engine.lifecycle] action=open mode=%s": ("mode",),
    "[word_engine.lifecycle] thread=%s action=init": ("int",),
    "[word_engine.lifecycle] thread=%s action=quit": ("int",),
    "[word_engine.lifecycle] thread=%s action=quit_timeout seconds=%s": ("int", "timeout"),
}
_STATIC_MESSAGES = frozenset({
    "[word_engine.lifecycle] action=retain_interactive_session",
    "[word_engine.lifecycle] action=no_process_handle",
    "[word_engine.lifecycle] action=start_word",
    "[word_engine.lifecycle] action=word_ready",
    "[word_engine.lifecycle] action=leave_documents_open",
    "[word_engine.lifecycle] action=opened",
    "[word_engine.lifecycle] action=save",
    "[word_engine.lifecycle] action=quit_failed",
    "[print] stage=word",
    "[print] stage=open_copy",
    "[print] stage=fill",
    "[print] stage=dialog",
    "[print] stage=closed",
    "[print] stage=copy",
})


def _valid_lifecycle_arg(kind: str, value: object) -> bool:
    if kind == "int":
        return type(value) is int
    if kind == "pid":
        return value is None or type(value) is int
    if kind == "bool":
        return type(value) is bool
    if kind == "mode":
        return value in ("preview", "fill")
    return value is None or type(value) in (int, float)


class _DiagnosticFormatter(logging.Formatter):
    """Keep local diagnostics independent of the UI text and exception payloads."""

    def format(self, record: logging.LogRecord) -> str:
        event = copy.copy(record)
        event.exc_info = event.exc_text = event.stack_info = None
        msg = event.msg if isinstance(event.msg, str) else ""
        args = event.args if isinstance(event.args, tuple) else None
        text = None
        count = _PREVIEW_TEMPLATES.get(msg)
        if count is not None and args is not None and len(args) == count and all(
            type(value) in (int, float) for value in args
        ):
            text = msg % args
        elif msg in _STATIC_MESSAGES and args == ():
            text = msg
        elif msg in _LIFECYCLE_TEMPLATES and args is not None:
            kinds = _LIFECYCLE_TEMPLATES[msg]
            if len(args) == len(kinds) and all(
                _valid_lifecycle_arg(kind, value) for kind, value in zip(kinds, args)
            ):
                text = msg % args
        if text is None:
            event.msg = "%s.%s:%d"
            event.args = (record.name, record.funcName, record.lineno)
        else:
            event.msg = text
            event.args = ()
        return super().format(event)


def setup_file_logger(name: str = "endohelper", log_file: str = "endohelper.log") -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    handler = RotatingFileHandler(log_file, maxBytes=1024 * 1024, backupCount=2, encoding="utf-8")
    handler.setFormatter(_DiagnosticFormatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(handler)
    logger.propagate = False
    return logger

import tkinter as tk
from typing import Optional

from endohelper.ui.app_log_service import AppLogService
from endohelper.ui.app_utils import setup_file_logger

LOGGER = setup_file_logger()


class UILoggerMixin:
    """UI logger with file mirror to endohelper.log."""

    status_txt: Optional[tk.Text] = None
    _log_max_lines: int = 500

    def _resolve_log_max_lines(self) -> int:
        try:
            return int(getattr(self, "_log_max_lines", 500) or 500)
        except Exception:
            return 500

    def _get_log_service(self) -> AppLogService:
        service = getattr(self, "_log_service", None)
        if isinstance(service, AppLogService):
            return service
        service = AppLogService(LOGGER, max_lines=self._resolve_log_max_lines())
        try:
            self._log_service = service
        except Exception:
            pass
        return service

    def _trim_log_lines(self) -> None:
        self._get_log_service().trim(self.status_txt, max_lines=self._resolve_log_max_lines())

    def clear_log(self) -> None:
        self._get_log_service().clear(self.status_txt)

    def get_log_text(self) -> str:
        return self._get_log_service().get_text(self.status_txt)

    def _log(self, prefix: str, msg: str, tag: str, level: str):
        compact = getattr(self, "_compact", None)
        if compact is not None:
            compact.status(msg, tag)
        self._get_log_service().log(
            self.status_txt,
            prefix=prefix,
            msg=msg,
            tag=tag,
            level=level,
            max_lines=self._resolve_log_max_lines(),
        )

    def log_ok(self, msg: str):
        self._log("[OK]", msg, "OK", "info")

    def log_info(self, msg: str):
        self._log("[INFO]", msg, "INFO", "info")

    def log_err(self, msg: str):
        self._log("[ERR]", msg, "ERR", "error")

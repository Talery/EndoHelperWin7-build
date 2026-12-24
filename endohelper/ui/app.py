import logging
import tkinter as tk

from endohelper.ui.app_actions_bridge import AppActionsBridgeMixin
from endohelper.ui.app_lifecycle import AppLifecycle
from endohelper.ui.app_log_service import AppLogService
from endohelper.ui.app_logger import UILoggerMixin
from endohelper.ui.app_protocol import AppProtocolMixin
from endohelper.ui.app_ui import AppUIMixin
from endohelper.ui.app_utils import setup_file_logger

LOGGER = setup_file_logger()
ENGINE_LOGGER = logging.getLogger(__name__)


class EndoHelperApp(
    tk.Tk,
    UILoggerMixin,
    AppUIMixin,
    AppProtocolMixin,
    AppActionsBridgeMixin,
):
    _log_max_lines = 500

    def __init__(self):
        super().__init__()
        self._log_service = AppLogService(LOGGER, max_lines=self._log_max_lines)
        self._lifecycle = AppLifecycle(ENGINE_LOGGER)
        self._lifecycle.startup(self)

    def get_protocol_texts(self) -> dict:
        return self.collect_protocol_texts()

    def _on_close(self) -> None:
        lifecycle = getattr(self, "_lifecycle", None)
        if lifecycle is not None and hasattr(lifecycle, "shutdown"):
            try:
                lifecycle.shutdown(self)
                return
            except Exception:
                pass
        self.destroy()


if __name__ == "__main__":
    app = EndoHelperApp()
    app.mainloop()

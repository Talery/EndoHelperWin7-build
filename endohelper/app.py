from __future__ import annotations

import logging
from typing import Any, Callable

LOGGER = logging.getLogger(__name__)


def create_app(app_factory: Callable[[], Any] | None = None):
    """Create the GUI application instance."""
    if app_factory is None:
        from endohelper.ui.app import EndoHelperApp

        app_factory = EndoHelperApp
    return app_factory()


def run_startup_update_preflight() -> bool:
    try:
        from endohelper.core.services.update_service import start_pending_update

        return bool(start_pending_update())
    except Exception:
        LOGGER.exception("Failed to execute startup update preflight")
        return False


def main() -> int:
    """Run EndoHelper GUI and return process exit code."""
    if run_startup_update_preflight():
        return 0
    app = create_app()
    app.mainloop()
    return 0

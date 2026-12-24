import logging
import time
from tkinter import ttk

from endohelper.ui.background_worker import UiBackgroundWorker
from endohelper.ui.protocol_controller import ProtocolController
from endohelper.ui.actions_controller import ActionsController
from endohelper.ui.menu_controller import MenuController
from endohelper.ui.state_manager import StateManager
from endohelper.ui.app_services import AppServices
from endohelper.features import is_enabled
from endohelper.ui.app_utils import install_text_shortcuts


def _shutdown_word_cache(*, force_all: bool = False) -> None:
    from endohelper.engines.template_word_com_placeholders import shutdown_word_cache

    shutdown_word_cache(force_all=force_all)


def _selected_table_path(app) -> str:
    try:
        context = app._resolve_study_table_context()
    except ValueError:
        return ""
    if not isinstance(context, dict):
        return ""
    return str(context.get("excel_path") or "").strip()


class AppLifecycle:
    def __init__(self, engine_logger: logging.Logger):
        self._engine_logger = engine_logger
        self._closing = False

    def startup(self, app) -> None:
        import os
        from tkinter import messagebox

        from endohelper.core.compact_drafts import clear_legacy_patient_data
        from endohelper.engines.word_com_preview_helpers import _schedule_stale_preview_dirs_cleanup
        from endohelper.ui.app_utils import get_app_dir

        if not clear_legacy_patient_data(get_app_dir(), os.environ.get("LOCALAPPDATA")):
            messagebox.showwarning(
                "Очистка прежних данных",
                "Не удалось полностью проверить или удалить старые черновики и номера исследований. "
                "Проверьте права доступа. Программа повторит очистку при следующем запуске.",
                parent=app,
            )

        _schedule_stale_preview_dirs_cleanup("endohelper_preview_", set(), max_age_seconds=24 * 60 * 60)
        app.services = AppServices()
        if is_enabled("word_preview_process"):
            from endohelper.engines.word_preview_process import WordPreviewProcess

            app.services.word_preview_process = WordPreviewProcess()

        worker = UiBackgroundWorker(
            app.after,
            self._engine_logger,
            on_stop=lambda: self._on_background_worker_stop(app),
        )
        app.services.background_worker = worker
        app.background_worker = worker
        worker.start()
        lookup_worker = UiBackgroundWorker(app.after, self._engine_logger)
        app.services.study_lookup_worker = lookup_worker
        lookup_worker.start()
        app.services.update_worker = UiBackgroundWorker(app.after, self._engine_logger)
        app.actions_controller = ActionsController(app)
        app.menu_controller = MenuController(app)
        app.state_manager = StateManager(app)

        app.title("EndoHelper - генератор протоколов")
        app.geometry("1080x720")
        app.minsize(860, 560)
        app.protocol("WM_DELETE_WINDOW", app._on_close)

        # 1) State and profile settings.
        app.init_state()
        self._maximize_main_window(app)
        app._set_protocol_controller(ProtocolController(app))
        self._configure_ttk_styles(app)

        # 2) UI and top menu.
        app.build_ui()
        install_text_shortcuts(app)

        # 3) Protocol templates and modules.
        app.load_text_variants()

        if os.path.splitext(_selected_table_path(app))[1].lower() in (".xlsx", ".xlsm"):
            from endohelper.engines.sheet_xlsx_openpyxl import preload_openpyxl

            lookup_worker.submit(
                "openpyxl_preload",
                preload_openpyxl,
                lambda _result: None,
                lambda _exc: None,
            )

        compact = getattr(app, "_compact", None)
        if compact is not None:
            compact.drafts.start()

        # 4) Initial focus on study number input.
        app.after(150, app.focus_study_no)

    def _on_background_worker_stop(self, app) -> None:
        services = getattr(app, "services", None)
        service = getattr(services, "word_preview_process", None) if services is not None else None
        try:
            if service is not None:
                service.close()
        except Exception:
            self._engine_logger.exception("[word_preview_process] stage=close_failed")
        finally:
            _shutdown_word_cache()

    @staticmethod
    def _maximize_main_window(app) -> None:
        for method_name, args in (
            ("state", ("zoomed",)),
            ("wm_state", ("zoomed",)),
            ("attributes", ("-zoomed", True)),
        ):
            method = getattr(app, method_name, None)
            if not callable(method):
                continue
            try:
                method(*args)
                return
            except Exception:
                continue

    def shutdown(self, app) -> None:
        if self._closing:
            return
        self._closing = True
        compact = getattr(app, "_compact", None)
        if compact is not None:
            compact.drafts.pause()
        app.withdraw()
        try:
            save_settings = getattr(app, "save_settings", None)
            if callable(save_settings):
                save_settings()
        except Exception:
            pass
        services = getattr(app, "services", None)
        preview_service = getattr(services, "word_preview_process", None) if services is not None else None
        if preview_service is not None:
            try:
                preview_service.cancel()
            except Exception:
                self._engine_logger.exception("[word_preview_process] stage=cancel_failed")
        update_worker = getattr(services, "update_worker", None)
        if update_worker is not None:
            update_worker.stop(timeout=0)
        lookup_worker = getattr(services, "study_lookup_worker", None)
        if lookup_worker is not None:
            lookup_worker.stop(timeout=0)
        worker = getattr(services, "background_worker", None)
        if worker is None:
            worker = getattr(app, "background_worker", None)
        self._finish_shutdown(app, worker, time.monotonic() + 6.0)

    def _finish_shutdown(self, app, worker, deadline: float) -> None:
        stopped = worker is None or worker.stop(timeout=0)
        if not stopped and time.monotonic() < deadline:
            # Keep Tk's event loop alive while the worker finishes its own COM cleanup.
            app.after(50, lambda: self._finish_shutdown(app, worker, deadline))
            return
        try:
            _shutdown_word_cache(force_all=not stopped)
        except Exception:
            self._engine_logger.exception("[word_engine.lifecycle] stage=shutdown_failed")
        finally:
            app.destroy()

    @staticmethod
    def _configure_ttk_styles(app) -> None:
        # Minimal and Win7-safe style customization.
        try:
            style = ttk.Style(app)
            style.configure("TButton", padding=(8, 4))
            style.configure("Primary.TButton", padding=(10, 5), font=("Segoe UI", 9, "bold"))
            style.configure("InsertSquare.TButton", padding=(2, 1), font=("Segoe UI", 8, "bold"))
            style.configure("Muted.TLabel", foreground="#4A4A4A")
            style.configure("PatientFound.TLabel", foreground="#1F5D2F")
            style.configure("PatientError.TLabel", foreground="#8B1E1E")
        except Exception:
            pass

import contextlib
import logging
import os
import queue
import runpy
import sys
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

from endohelper.features import is_enabled, refresh_feature_map
from endohelper.ui.app_lifecycle import AppLifecycle
from tests.test_office_stall import (
    _PreviewActions,
    _lifecycle_app,
    _queue_after,
    _worker,
)

WAIT_SECONDS = 2.0
LOGGER = logging.getLogger("tests.test_word_preview_pilot")


class _RoutedPreviewActions(_PreviewActions):
    def __init__(self, worker, service, template_path):
        super().__init__(worker)
        self.services.word_preview_process = service
        self.template_path = template_path

    def _build_generation_snapshot(self, for_preview, **kwargs):
        self.snapshots += 1
        return {"template_path": self.template_path, "operation": None}


class _DraftPreviewActions(_PreviewActions):
    def _prepare_snapshot_fields(self, snapshot):
        return {"PatientName": self.draft_text}


class _TimeoutThenSuccessService:
    def __init__(self):
        self.calls = []
        self.started = threading.Event()
        self.release = threading.Event()

    def preview(self, template_path, fields):
        self.calls.append((template_path, fields))
        if len(self.calls) == 1:
            self.started.set()
            self.release.wait(timeout=WAIT_SECONDS)
            raise TimeoutError("Предпросмотр Word не завершился вовремя")
        return None

    def cancel(self):
        return None

    def close(self):
        return None


def _deliver(ui_queue):
    delay, callback = ui_queue.get(timeout=WAIT_SECONDS)
    assert delay == 0
    callback()


def _stop_worker(worker, release=None):
    if release is not None:
        release.set()
    worker.stop(timeout=0)
    return worker.stop(timeout=WAIT_SECONDS)


class TestWordPreviewPilotFeature(unittest.TestCase):
    def tearDown(self):
        refresh_feature_map()

    def test_word_preview_process_disabled_by_default_and_env_enabled(self):
        with mock.patch.dict(os.environ, {"ENDOHELPER_FEATURES": ""}, clear=False):
            refresh_feature_map()
            self.assertFalse(is_enabled("word_preview_process"))
        with mock.patch.dict(
            os.environ,
            {"ENDOHELPER_FEATURES": "+word_preview_process"},
            clear=False,
        ):
            refresh_feature_map()
            self.assertTrue(is_enabled("word_preview_process"))


class TestWordPreviewPilotRouting(unittest.TestCase):
    def test_background_preview_routes_word_files_to_service(self):
        for suffix in (".doc", ".docx", ".docm", ".dotx", ".dotm", ".DOCX"):
            with self.subTest(suffix=suffix):
                ui_queue = queue.Queue()
                worker = _worker(_queue_after(ui_queue))
                self.addCleanup(worker.stop, WAIT_SECONDS)
                service = mock.Mock()
                template_path = "template" + suffix
                app = _RoutedPreviewActions(worker, service, template_path)
                with mock.patch("endohelper.ui.app_actions.preview_template_document") as legacy:
                    app.preview()
                    _deliver(ui_queue)

                service.preview.assert_called_once_with(
                    template_path, {"PatientName": "Test"}
                )
                legacy.assert_not_called()
                self.assertEqual(app._busy_op_name, None)
                self.assertIn(("ok", "Предпросмотр открыт."), app.logs)

    def test_background_preview_uses_legacy_for_odt_or_missing_service(self):
        scenarios = (
            ("template.ODT", mock.Mock()),
            ("template.odt", mock.Mock()),
            ("template.docx", None),
        )
        for template_path, service in scenarios:
            with self.subTest(template_path=template_path, has_service=service is not None):
                ui_queue = queue.Queue()
                worker = _worker(_queue_after(ui_queue))
                self.addCleanup(worker.stop, WAIT_SECONDS)
                app = _RoutedPreviewActions(worker, service, template_path)
                with mock.patch("endohelper.ui.app_actions.preview_template_document") as legacy:
                    app.preview()
                    _deliver(ui_queue)

                legacy.assert_called_once_with(
                    template_path, {"PatientName": "Test"}
                )
                if service is not None:
                    service.preview.assert_not_called()
                self.assertEqual(app._busy_op_name, None)


class TestWordPreviewPilotTimeout(unittest.TestCase):
    def test_timeout_keeps_draft_resets_busy_and_next_preview_succeeds(self):
        service = _TimeoutThenSuccessService()
        ui_queue = queue.Queue()
        worker = _worker(_queue_after(ui_queue))
        self.addCleanup(_stop_worker, worker, service.release)
        app = _DraftPreviewActions(worker)
        app.services.word_preview_process = service
        app.draft_text = "Первый текст"

        app.preview()
        self.assertTrue(service.started.wait(WAIT_SECONDS))
        self.assertEqual(service.calls, [("template.docx", {"PatientName": "Первый текст"})])
        app.preview()
        self.assertEqual(app.snapshots, 1)
        app.draft_text = "Второй текст"

        service.release.set()
        _deliver(ui_queue)
        self.assertEqual(len(service.calls), 1)
        self.assertEqual(app.snapshots, 1)
        self.assertEqual(app._busy_op_name, None)
        self.assertEqual(app.draft_text, "Второй текст")
        self.assertTrue(
            any(
                kind == "err" and "не завершился вовремя" in msg
                for kind, msg in app.logs
            )
        )
        for widget in app._buttons:
            self.assertEqual(
                widget.configure.call_args_list,
                [mock.call(state="disabled"), mock.call(state="normal")],
            )

        app.preview()
        _deliver(ui_queue)
        self.assertEqual(
            service.calls,
            [
                ("template.docx", {"PatientName": "Первый текст"}),
                ("template.docx", {"PatientName": "Второй текст"}),
            ],
        )
        self.assertEqual(app._busy_op_name, None)
        self.assertEqual(app.draft_text, "Второй текст")
        self.assertIn(("ok", "Предпросмотр открыт."), app.logs)


class TestWordPreviewPilotLifecycle(unittest.TestCase):
    def tearDown(self):
        refresh_feature_map()

    def _startup(self, flags, fake_module, *, real_workers=False):
        app = mock.Mock()
        app.after = mock.Mock()
        lifecycle = AppLifecycle(LOGGER)
        stack = contextlib.ExitStack()
        stack.enter_context(
            mock.patch.dict(os.environ, {"ENDOHELPER_FEATURES": flags}, clear=False)
        )
        stack.enter_context(
            mock.patch(
                "endohelper.core.compact_drafts.clear_legacy_patient_data",
                return_value=True,
            )
        )
        stack.enter_context(
            mock.patch(
                "endohelper.engines.word_com_preview_helpers._schedule_stale_preview_dirs_cleanup"
            )
        )
        stack.enter_context(mock.patch("endohelper.ui.app_lifecycle.ProtocolController"))
        stack.enter_context(
            mock.patch("endohelper.ui.app_lifecycle.install_text_shortcuts")
        )
        stack.enter_context(mock.patch.object(lifecycle, "_configure_ttk_styles"))
        stack.enter_context(
            mock.patch.dict(
                sys.modules,
                {"endohelper.engines.word_preview_process": fake_module},
            )
        )
        if not real_workers:
            stack.enter_context(
                mock.patch(
                    "endohelper.ui.app_lifecycle.UiBackgroundWorker",
                    side_effect=[mock.Mock(), mock.Mock(), mock.Mock()],
                )
            )
        return app, lifecycle, stack

    def test_startup_creates_service_only_when_feature_enabled(self):
        service = mock.Mock()
        fake_module = SimpleNamespace(WordPreviewProcess=mock.Mock(return_value=service))

        app, lifecycle, stack = self._startup("", fake_module)
        with stack:
            refresh_feature_map()
            lifecycle.startup(app)
        fake_module.WordPreviewProcess.assert_not_called()
        self.assertIsNone(app.services.word_preview_process)

        app, lifecycle, stack = self._startup("+word_preview_process", fake_module)
        with stack:
            refresh_feature_map()
            lifecycle.startup(app)
        fake_module.WordPreviewProcess.assert_called_once_with()
        self.assertIs(app.services.word_preview_process, service)

    def test_shutdown_cancels_service_from_ui_without_waiting(self):
        for cancel_fails in (False, True):
            with self.subTest(cancel_fails=cancel_fails):
                service = mock.Mock()
                if cancel_fails:
                    service.cancel.side_effect = RuntimeError("cancel failed")
                worker = mock.Mock()
                worker.stop.return_value = True
                app = _lifecycle_app(mock.Mock(), worker)
                app.services.word_preview_process = service
                lifecycle = AppLifecycle(LOGGER)
                with mock.patch(
                    "endohelper.ui.app_lifecycle._shutdown_word_cache"
                ) as word_shutdown:
                    lifecycle.shutdown(app)

                service.cancel.assert_called_once_with()
                service.close.assert_not_called()
                worker.stop.assert_called_once_with(timeout=0)
                app.destroy.assert_called_once_with()
                word_shutdown.assert_called_once_with(force_all=False)

    def test_worker_on_stop_closes_service_and_always_runs_word_shutdown(self):
        for close_fails in (False, True):
            with self.subTest(close_fails=close_fails):
                service = mock.Mock()
                if close_fails:
                    service.close.side_effect = RuntimeError("close failed")
                fake_module = SimpleNamespace(
                    WordPreviewProcess=mock.Mock(return_value=service)
                )
                app, lifecycle, stack = self._startup(
                    "+word_preview_process",
                    fake_module,
                    real_workers=True,
                )
                with stack:
                    refresh_feature_map()
                    lifecycle.startup(app)
                    workers = [
                        app.services.background_worker,
                        app.services.study_lookup_worker,
                        app.services.update_worker,
                    ]
                    self.assertIs(app.services.word_preview_process, service)
                    with mock.patch(
                        "endohelper.ui.app_lifecycle._shutdown_word_cache"
                    ) as word_shutdown:
                        try:
                            self.assertTrue(
                                app.services.background_worker.stop(timeout=WAIT_SECONDS)
                            )
                        finally:
                            for worker in workers:
                                worker.stop(timeout=WAIT_SECONDS)

                service.close.assert_called_once_with()
                word_shutdown.assert_called_once_with()


class TestWordPreviewPilotEntrypoint(unittest.TestCase):
    def test_gui_calls_freeze_support_before_main_when_frozen(self):
        events = []

        def _freeze():
            events.append("freeze")

        def _main():
            events.append("main")
            return 0

        with mock.patch.object(sys, "frozen", True, create=True), mock.patch(
            "multiprocessing.freeze_support", side_effect=_freeze
        ), mock.patch("endohelper.app.main", side_effect=_main), mock.patch.dict(
            os.environ, {}, clear=False
        ):
            with self.assertRaises(SystemExit) as caught:
                runpy.run_path("gui.py", run_name="__main__")

        self.assertEqual(caught.exception.code, 0)
        self.assertEqual(events, ["freeze", "main"])


if __name__ == "__main__":
    unittest.main()

import logging
import queue
import threading
import tkinter as tk
import unittest
from types import SimpleNamespace
from unittest import mock

from endohelper.ui.app_actions_background import AppActionsBackgroundMixin
from endohelper.ui.app_actions_generation_preview import AppActionsGenerationPreviewMixin
from endohelper.ui.app_lifecycle import AppLifecycle
from endohelper.ui.background_worker import UiBackgroundWorker

WAIT_SECONDS = 2.0
LOGGER = logging.getLogger("tests.test_office_stall")


class _PreviewActions(AppActionsGenerationPreviewMixin, AppActionsBackgroundMixin):
    _logger = LOGGER

    def __init__(self, worker):
        self.services = SimpleNamespace(background_worker=worker)
        self._busy_op_name = None
        self._busy_op_id = None
        self._buttons = [mock.Mock() for _ in range(4)]
        self.btn_generate, self.btn_consent, self.btn_preview, self.btn_print = self._buttons
        self.run_progress = mock.Mock()
        self.logs = []
        self.snapshots = 0

    def _build_generation_snapshot(self, for_preview, **kwargs):
        self.snapshots += 1
        return {"template_path": "template.docx", "operation": None}

    def _prepare_snapshot_fields(self, snapshot):
        return {"PatientName": "Test"}

    def log_info(self, msg):
        self.logs.append(("info", msg))

    def log_ok(self, msg):
        self.logs.append(("ok", msg))

    def log_err(self, msg):
        self.logs.append(("err", msg))


def _queue_after(q):
    return lambda delay, callback: q.put((delay, callback))


def _worker(ui_after):
    worker = UiBackgroundWorker(ui_after, LOGGER)
    worker.start()
    return worker


def _release(worker, release):
    worker.stop(timeout=0)
    release.set()
    worker.stop(timeout=WAIT_SECONDS)


def _lifecycle_app(after, worker):
    services = SimpleNamespace(
        background_worker=worker,
        study_lookup_worker=mock.Mock(),
        update_worker=mock.Mock(),
    )
    return SimpleNamespace(
        services=services,
        withdraw=mock.Mock(),
        save_settings=mock.Mock(),
        after=after,
        destroy=mock.Mock(),
    )


def _office_call(started, release, timed_out, calls=None):
    def _call(template_path, fields):
        if calls is not None:
            calls.append((template_path, fields))
        started.set()
        if not release.wait(timeout=WAIT_SECONDS):
            timed_out.append(True)

    return _call


class TestOfficeStallHeadless(unittest.TestCase):
    def test_stalled_preview_keeps_busy_and_blocks_repeat(self):
        started, release = threading.Event(), threading.Event()
        timed_out, calls, ui = [], [], queue.Queue()
        worker = _worker(_queue_after(ui))
        app = _PreviewActions(worker)
        self.addCleanup(_release, worker, release)
        with mock.patch("endohelper.ui.app_actions.preview_template_document",
                        side_effect=_office_call(started, release, timed_out, calls)):
            app.preview()
            self.assertTrue(started.wait(WAIT_SECONDS))
            self.assertEqual(calls, [("template.docx", {"PatientName": "Test"})])
            self.assertEqual(
                (app._busy_op_name, app._busy_op_id is not None),
                ("preview", True),
            )
            for widget in app._buttons:
                widget.configure.assert_called_once_with(state="disabled")
            app.run_progress.start.assert_called_once_with()
            app.preview()
            repeated = []
            app._run_background(
                "print",
                lambda: repeated.append(1),
                lambda _r: None,
                lambda _e: None,
            )
            self.assertEqual((app.snapshots, len(calls), repeated), (1, 1, []))
            self.assertTrue(ui.empty())
            release.set()
            delay, callback = ui.get(timeout=WAIT_SECONDS)
            self.assertEqual(delay, 0)
            callback()
        self.assertEqual(timed_out, [])
        self.assertEqual((app._busy_op_name, app._busy_op_id), (None, None))
        for widget in app._buttons:
            self.assertEqual(
                widget.configure.call_args_list,
                [
                    mock.call(state="disabled"),
                    mock.call(state="normal"),
                ],
            )
        app.run_progress.stop.assert_called_once_with()
        self.assertIn(("ok", "Предпросмотр открыт."), app.logs)

    def test_close_defers_destroy_until_worker_stops_and_drops_late_result(self):
        started, release = threading.Event(), threading.Event()
        timed_out, ui = [], queue.Queue()
        after = _queue_after(ui)
        worker = _worker(after)
        app, close_app = _PreviewActions(worker), _lifecycle_app(after, worker)
        lifecycle = AppLifecycle(LOGGER)
        self.addCleanup(_release, worker, release)
        with mock.patch("endohelper.ui.app_actions.preview_template_document",
                        side_effect=_office_call(started, release, timed_out)), \
                mock.patch("endohelper.ui.app_lifecycle._shutdown_word_cache") as word_shutdown:
            app.preview()
            self.assertTrue(started.wait(WAIT_SECONDS))
            lifecycle.shutdown(close_app)
            close_app.withdraw.assert_called_once_with()
            close_app.save_settings.assert_called_once_with()
            close_app.services.update_worker.stop.assert_called_once_with(
                timeout=0
            )
            close_app.services.study_lookup_worker.stop.assert_called_once_with(
                timeout=0
            )
            close_app.destroy.assert_not_called()
            delay, retry = ui.get(timeout=WAIT_SECONDS)
            self.assertEqual(delay, 50)
            lifecycle.shutdown(close_app)
            close_app.withdraw.assert_called_once_with()
            self.assertTrue(ui.empty())
            release.set()
            self.assertTrue(worker.stop(timeout=WAIT_SECONDS))
            self.assertTrue(ui.empty())
            self.assertEqual(app._busy_op_name, "preview")
            self.assertNotIn(("ok", "Предпросмотр открыт."), app.logs)
            retry()
            close_app.destroy.assert_called_once_with()
            word_shutdown.assert_called_once_with(force_all=False)
            self.assertNotIn(("ok", "Предпросмотр открыт."), app.logs)

    def test_shutdown_deadline_destroys_without_waiting_for_stalled_call(self):
        started, release = threading.Event(), threading.Event()
        timed_out, ui = [], queue.Queue()
        after = _queue_after(ui)
        worker = _worker(after)
        app, close_app = _PreviewActions(worker), _lifecycle_app(after, worker)
        lifecycle = AppLifecycle(LOGGER)
        self.addCleanup(_release, worker, release)
        with mock.patch("endohelper.ui.app_actions.preview_template_document",
                        side_effect=_office_call(started, release, timed_out)), \
                mock.patch("endohelper.ui.app_lifecycle.time") as fake_time, \
                mock.patch("endohelper.ui.app_lifecycle._shutdown_word_cache") as word_shutdown:
            fake_time.monotonic.side_effect = [100.0, 107.0]
            app.preview()
            self.assertTrue(started.wait(WAIT_SECONDS))
            lifecycle.shutdown(close_app)
            close_app.destroy.assert_called_once_with()
            self.assertTrue(ui.empty())
            word_shutdown.assert_called_once_with(force_all=True)


class TestOfficeStallTk(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest("Tk display unavailable: %s" % exc)
        self.root.withdraw()
        self.addCleanup(self.root.destroy)

    def test_text_input_works_and_repeat_command_is_ignored_while_stalled(self):
        started, release = threading.Event(), threading.Event()
        timed_out = []
        worker = _worker(self.root.after)
        app = _PreviewActions(worker)
        buttons = [tk.Button(self.root) for _ in range(4)]
        app._buttons = buttons
        (
            app.btn_generate,
            app.btn_consent,
            app.btn_preview,
            app.btn_print,
        ) = buttons
        text, entry = tk.Text(self.root), tk.Entry(self.root)
        self.addCleanup(_release, worker, release)
        with mock.patch("endohelper.ui.app_actions.preview_template_document",
                        side_effect=_office_call(started, release, timed_out)):
            app.preview()
            self.assertTrue(started.wait(WAIT_SECONDS))
            for button in buttons:
                self.assertEqual(str(button.cget("state")), "disabled")

            def type_text():
                entry.insert(0, "12345")
                text.insert("end", "Введено во время ожидания")

            self.root.after(0, type_text)
            self.root.update()
            self.assertEqual(
                (entry.get(), text.get("1.0", "end-1c")),
                ("12345", "Введено во время ожидания"),
            )
            app.preview()
            self.assertEqual(app.snapshots, 1)
            self.assertEqual(str(buttons[2].cget("state")), "disabled")
            self.root.update()


if __name__ == "__main__":
    unittest.main()

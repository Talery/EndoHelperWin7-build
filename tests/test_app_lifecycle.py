import unittest
from unittest import mock

from endohelper.engines.sheet_xlsx_openpyxl import preload_openpyxl
from endohelper.ui.app_lifecycle import AppLifecycle


class _FakeApp:
    def __init__(self):
        self.calls = []

    def state(self, value):
        self.calls.append(("state", value))


class _FakeAppWithFallback:
    def __init__(self):
        self.calls = []

    def state(self, _value):
        raise RuntimeError("state unsupported")

    def wm_state(self, value):
        self.calls.append(("wm_state", value))


class _FakeAppWithAttributesFallback:
    def __init__(self):
        self.calls = []

    def state(self, _value):
        raise RuntimeError("state unsupported")

    def wm_state(self, _value):
        raise RuntimeError("wm_state unsupported")

    def attributes(self, key, value):
        self.calls.append(("attributes", key, value))


class TestAppLifecycle(unittest.TestCase):
    @mock.patch("endohelper.core.compact_drafts.clear_legacy_patient_data", return_value=True)
    def test_startup_does_not_schedule_word(self, cleanup):
        app = mock.Mock()
        lifecycle = AppLifecycle(mock.Mock())
        word_worker, lookup_worker = mock.Mock(), mock.Mock()
        with mock.patch(
            "endohelper.engines.word_com_preview_helpers._schedule_stale_preview_dirs_cleanup"
        ), mock.patch(
            "endohelper.ui.app_lifecycle.UiBackgroundWorker", side_effect=[word_worker, lookup_worker, mock.Mock()],
        ), mock.patch(
            "endohelper.ui.app_lifecycle.ProtocolController"
        ), mock.patch("endohelper.ui.app_lifecycle.install_text_shortcuts"), mock.patch.object(
            lifecycle, "_configure_ttk_styles"
        ):
            lifecycle.startup(app)

        cleanup.assert_called_once()
        word_worker.start.assert_called_once_with()
        lookup_worker.start.assert_called_once_with()
        self.assertIs(app.services.study_lookup_worker, lookup_worker)
        app.after.assert_called_once_with(150, app.focus_study_no)

    @mock.patch("endohelper.core.compact_drafts.clear_legacy_patient_data", return_value=True)
    def test_startup_preloads_openpyxl_for_xlsx_after_text_variants(self, cleanup):
        app = mock.Mock()
        app._resolve_study_table_context.return_value = {"excel_path": "journal.XLSM"}
        lifecycle = AppLifecycle(mock.Mock())
        word_worker, lookup_worker = mock.Mock(), mock.Mock()
        events = []
        app.load_text_variants.side_effect = lambda: events.append("text_variants")
        lookup_worker.submit.side_effect = lambda *args, **kwargs: events.append("submit")
        with mock.patch(
            "endohelper.engines.word_com_preview_helpers._schedule_stale_preview_dirs_cleanup"
        ), mock.patch(
            "endohelper.ui.app_lifecycle.UiBackgroundWorker",
            side_effect=[word_worker, lookup_worker, mock.Mock()],
        ), mock.patch(
            "endohelper.ui.app_lifecycle.ProtocolController"
        ), mock.patch("endohelper.ui.app_lifecycle.install_text_shortcuts"), mock.patch.object(
            lifecycle, "_configure_ttk_styles"
        ):
            lifecycle.startup(app)

        self.assertEqual(events, ["text_variants", "submit"])
        op_name, target = lookup_worker.submit.call_args.args[:2]
        self.assertEqual(op_name, "openpyxl_preload")
        self.assertIs(target, preload_openpyxl)

    @mock.patch("endohelper.core.compact_drafts.clear_legacy_patient_data", return_value=True)
    def test_startup_preloads_openpyxl_only_for_xlsx_or_xlsm(self, cleanup):
        scenarios = (
            ({"excel_path": "journal.ods"}, False),
            ({"excel_path": "journal.xlsx"}, True),
            (ValueError("no context"), False),
            ({}, False),
            (None, False),
        )
        for context, expected in scenarios:
            with self.subTest(context=context):
                app = mock.Mock()
                if isinstance(context, Exception):
                    app._resolve_study_table_context.side_effect = context
                else:
                    app._resolve_study_table_context.return_value = context
                lifecycle = AppLifecycle(mock.Mock())
                lookup_worker = mock.Mock()
                with mock.patch(
                    "endohelper.engines.word_com_preview_helpers._schedule_stale_preview_dirs_cleanup"
                ), mock.patch(
                    "endohelper.ui.app_lifecycle.UiBackgroundWorker",
                    side_effect=[mock.Mock(), lookup_worker, mock.Mock()],
                ), mock.patch(
                    "endohelper.ui.app_lifecycle.ProtocolController"
                ), mock.patch("endohelper.ui.app_lifecycle.install_text_shortcuts"), mock.patch.object(
                    lifecycle, "_configure_ttk_styles"
                ):
                    lifecycle.startup(app)

                self.assertEqual(lookup_worker.submit.called, expected)

    def test_shutdown_keeps_ui_events_running_until_worker_stops(self):
        app = mock.Mock()
        worker = app.services.background_worker
        worker.stop.side_effect = [False, True]
        lifecycle = AppLifecycle(mock.Mock())
        with mock.patch("endohelper.ui.app_lifecycle._shutdown_word_cache") as shutdown_word:
            lifecycle.shutdown(app)
            app.destroy.assert_not_called()
            _delay, finish = app.after.call_args.args
            finish()

        self.assertEqual(worker.stop.call_args_list, [mock.call(timeout=0), mock.call(timeout=0)])
        app.services.study_lookup_worker.stop.assert_called_once_with(timeout=0)
        shutdown_word.assert_called_once_with(force_all=False)
        app.destroy.assert_called_once_with()

    def test_maximize_main_window_uses_state_zoomed(self):
        app = _FakeApp()

        AppLifecycle._maximize_main_window(app)

        self.assertEqual(app.calls, [("state", "zoomed")])

    def test_maximize_main_window_falls_back_to_wm_state(self):
        app = _FakeAppWithFallback()

        AppLifecycle._maximize_main_window(app)

        self.assertEqual(app.calls, [("wm_state", "zoomed")])

    def test_maximize_main_window_falls_back_to_attributes(self):
        app = _FakeAppWithAttributesFallback()

        AppLifecycle._maximize_main_window(app)

        self.assertEqual(app.calls, [("attributes", "-zoomed", True)])


if __name__ == "__main__":
    unittest.main()

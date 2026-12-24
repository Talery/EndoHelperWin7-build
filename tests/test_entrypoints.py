import runpy
import unittest
from unittest import mock

from endohelper import app as endo_app


class _DummyApp:
    def __init__(self):
        self.mainloop_called = False

    def mainloop(self):
        self.mainloop_called = True


class TestEntrypoints(unittest.TestCase):
    def test_create_app_uses_custom_factory(self):
        app = endo_app.create_app(_DummyApp)
        self.assertIsInstance(app, _DummyApp)

    def test_main_runs_mainloop_and_returns_zero(self):
        dummy = _DummyApp()
        with mock.patch("endohelper.app.create_app", return_value=dummy), mock.patch(
            "endohelper.app.run_startup_update_preflight",
            return_value=False,
        ):
            code = endo_app.main()
        self.assertEqual(code, 0)
        self.assertTrue(dummy.mainloop_called)

    def test_main_returns_zero_when_updater_takes_over(self):
        with mock.patch("endohelper.app.run_startup_update_preflight", return_value=True), mock.patch(
            "endohelper.app.create_app",
        ) as create_app_mock:
            code = endo_app.main()
        self.assertEqual(code, 0)
        create_app_mock.assert_not_called()

    def test_gui_script_delegates_to_package_main(self):
        with mock.patch("endohelper.app.main", return_value=0) as main_mock:
            with self.assertRaises(SystemExit) as ctx:
                runpy.run_path("gui.py", run_name="__main__")
        self.assertEqual(ctx.exception.code, 0)
        main_mock.assert_called_once()

    def test_python_m_endohelper_uses_package_main(self):
        with mock.patch("endohelper.app.main", return_value=0) as main_mock:
            with self.assertRaises(SystemExit) as ctx:
                runpy.run_module("endohelper", run_name="__main__")
        self.assertEqual(ctx.exception.code, 0)
        main_mock.assert_called_once()


if __name__ == "__main__":
    unittest.main()

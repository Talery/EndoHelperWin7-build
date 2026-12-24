import unittest
from unittest import mock

from endohelper.ui import app_utils


class TestAppUtilsShortcutsWrappers(unittest.TestCase):
    def test_bind_text_widget_shortcuts_wrapper_delegates(self):
        widget = object()
        with mock.patch("endohelper.ui.text_shortcuts._bind_text_widget_shortcuts") as bind_mock:
            app_utils._bind_text_widget_shortcuts(widget)
        bind_mock.assert_called_once_with(widget)

    def test_install_text_shortcuts_wrapper_delegates(self):
        root = object()
        with mock.patch("endohelper.ui.text_shortcuts.install_text_shortcuts") as install_mock:
            app_utils.install_text_shortcuts(root)
        install_mock.assert_called_once_with(root)


if __name__ == "__main__":
    unittest.main()

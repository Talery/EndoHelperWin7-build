import unittest
from types import SimpleNamespace

from endohelper.ui.text_shortcuts import _bind_text_widget_shortcuts, install_text_shortcuts


class _FakeWidget:
    def __init__(self):
        self.bindings = {}
        self.generated = []

    def bind(self, sequence, handler, add=None):
        self.bindings.setdefault(sequence, []).append((handler, add))

    def event_generate(self, sequence):
        self.generated.append(sequence)

    def cget(self, _name):
        return "normal"


class _FakeRoot:
    def __init__(self):
        self.class_bindings = {}

    def bind_class(self, cls_name, sequence, handler, add=None):
        self.class_bindings[(cls_name, sequence)] = (handler, add)


class TestTextShortcuts(unittest.TestCase):
    def test_bind_text_widget_shortcuts_registers_handlers_and_copy_action(self):
        widget = _FakeWidget()

        _bind_text_widget_shortcuts(widget)

        self.assertIn("<Control-c>", widget.bindings)
        self.assertIn("<Control-KeyPress>", widget.bindings)

        handler, _add = widget.bindings["<Control-c>"][0]
        result = handler(SimpleNamespace(widget=widget))
        self.assertEqual(result, "break")
        self.assertIn("<<Copy>>", widget.generated)

    def test_install_text_shortcuts_registers_class_bindings(self):
        root = _FakeRoot()

        install_text_shortcuts(root)

        self.assertIn(("Text", "<Control-KeyPress>"), root.class_bindings)
        self.assertIn(("TCombobox", "<Control-KeyPress>"), root.class_bindings)
        self.assertIn(("Text", "<Button-3>"), root.class_bindings)
        self.assertIn(("TEntry", "<Button-3>"), root.class_bindings)


if __name__ == "__main__":
    unittest.main()

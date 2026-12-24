"""Проверки быстрых размеров в сантиметрах."""
import tkinter as tk
import unittest

from endohelper.ui.exam_details import edit_details
from endohelper.ui.finding_instances import FindingInstances
from endohelper.ui.size_presets import SIZE_PRESETS, is_size_cm_field, preset_row


def all_widgets(widget):
    for child in widget.winfo_children():
        yield child
        yield from all_widgets(child)


class SizePresetsLogicTest(unittest.TestCase):
    def test_only_number_cm_fields(self):
        self.assertTrue(is_size_cm_field("cm", "Размер", "number"))
        self.assertTrue(is_size_cm_field("size", "Размер, см", "number"))
        self.assertTrue(is_size_cm_field("size", "Размер в сантиметрах", "number"))
        self.assertFalse(is_size_cm_field("size", "Длина, мм", "number"))
        self.assertFalse(is_size_cm_field("cm", "Размер, мм", "number"))
        self.assertFalse(is_size_cm_field("size", "Площадь, см²", "number"))
        self.assertFalse(is_size_cm_field("count", "Количество", "number"))
        self.assertFalse(is_size_cm_field("size", "Площадь, см2", "number"))
        self.assertFalse(is_size_cm_field("size", "Размер, см", "text"))
        self.assertFalse(is_size_cm_field("cm", "Размер", "choice"))


class SizePresetsWidgetsTest(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.root.destroy)
        self.root.update()

    def test_preset_row_only_sets_variable(self):
        var = tk.StringVar(self.root, value="")
        row = preset_row(self.root, var)
        buttons = [w for w in all_widgets(row) if isinstance(w, tk.Button)]
        self.assertEqual([b.cget("text") for b in buttons], list(SIZE_PRESETS))
        buttons[2].invoke()
        self.assertEqual(var.get(), "0,5")

    def test_instances_initial_index_and_presets(self):
        form = {"fields": [{"key": "size", "label": "Размер, см", "type": "number"}],
                "description": "Размер [size]", "conclusion": ""}
        rows = [{"size": "5"}, {"size": "4"}]
        saved = []
        win = FindingInstances(self.root, "Полип", form, rows, saved.append, initial_index=1)
        self.assertEqual(win.variables["size"].get(), "4")
        preset = next(w for w in all_widgets(win.fields_frame)
                      if isinstance(w, tk.Button) and w.cget("text") == "0,5")
        preset.invoke()
        self.assertEqual(win.variables["size"].get(), "0,5")
        self.assertFalse(saved)
        win._apply()
        self.assertEqual(saved[0][1]["size"], "0,5")

    def test_exam_details_adds_presets_only_for_cm(self):
        form = {"action": "append",
                "description": "[base] [size] [count]",
                "fields": [{"key": "base", "label": "Основа", "type": "choice", "options": ["А"]},
                           {"key": "size", "label": "Размер, см", "type": "number"},
                           {"key": "count", "label": "Количество", "type": "number"}]}
        values = {"base": "А", "size": "", "count": ""}
        win = edit_details(self.root, "Параметр", form, values, lambda _v: None)
        buttons = [w for w in all_widgets(win) if isinstance(w, tk.Button)]
        presets = [b for b in buttons if b.cget("text") in SIZE_PRESETS]
        self.assertEqual([b.cget("text") for b in presets], list(SIZE_PRESETS))
        presets[0].invoke()
        entries = [w for w in all_widgets(win) if isinstance(w, tk.Entry)]
        self.assertIn("0,2", [e.get() for e in entries])


if __name__ == "__main__":
    unittest.main()

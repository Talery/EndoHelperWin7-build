"""Проверки переключателей Compact с прежними и пользовательскими вариантами."""
import json
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from endohelper.ui.exam_controls import ExamControls


def buttons(widget):
    for child in widget.winfo_children():
        if isinstance(child, (tk.Button, tk.Checkbutton)):
            yield child
        yield from buttons(child)


class TestExamControls(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.root.destroy)
        self.root.update()
        self.panel = Mock()
        app = self.panel.app
        app.profile_var = tk.StringVar(self.root)
        app.exam_parameters = {}
        app.classifications = {}
        app.module_params = {}
        self.choice = tk.StringVar(self.root)
        app._section_choice_var.return_value = self.choice

    def build(self, profile, section, variants):
        app = self.panel.app
        app.profile_var.set(profile)
        app._section_variants.return_value = dict.fromkeys(variants, "Текст")
        self.choice.set(variants[0])
        view = ExamControls(self.root, self.panel, section)
        view.pack()
        view.refresh()
        self.root.update()
        return list(buttons(view))

    def test_one_variant_and_custom_order(self):
        self.assertFalse(self.build("gastroscopy", "esophagus", ["Норма"]))
        names = ["Норма", "Оперированный желудок", "Авторский вариант"]
        controls = self.build("gastroscopy", "stomach", names)
        self.assertEqual([b.cget("text") for b in controls], names)
        controls[2].invoke()
        self.panel.choose_variant.assert_called_once_with("stomach", names[2])

    def test_cancel_does_not_leave_checkmark(self):
        control, = self.build("gastroscopy", "stomach", ["Норма", "Оперированный желудок"])
        control.invoke()
        self.panel.choose_variant.assert_called_once_with("stomach", "Оперированный желудок")
        self.assertFalse(self.root.getboolean(self.root.getvar(control.cget("variable"))))

    def test_return_from_incomplete_to_regular_variant(self):
        values = json.dumps({"level": "сигмовидной кишки", "reason": "Тест"})
        self.panel.app.module_params["duodenum"] = {"__exam__": {"__incomplete__": values}}
        controls = self.build("colonoscopy", "duodenum", ["Купол", "ТОПК"])
        for button in controls[:2]:
            button.invoke()
            self.panel.choose_variant.assert_called_with("duodenum", button.cget("text"))

    def test_user_choices_and_details(self):
        form = {"fields": [{"key": "x", "label": "X", "type": "choice", "options": ["А", "Б"]},
                           {"key": "note", "label": "Заметка", "type": "text"}],
                "action": "append", "description": "[x]"}
        self.panel.app.exam_parameters["stomach"] = {"Вариант": form}
        controls = self.build("gastroscopy", "stomach", ["Норма"])
        with patch("endohelper.ui.exam_controls.edit_details") as edit:
            controls[1].invoke()
            self.panel.change_parameter.assert_not_called()
            self.assertEqual(edit.call_args.args[3]["x"], "Б")
            values = {"x": "Б", "note": "Пример"}
            edit.call_args.args[4](values)
            self.panel.change_parameter.assert_called_once_with("stomach", "Вариант", values)

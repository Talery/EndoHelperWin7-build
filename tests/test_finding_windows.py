"""Проверки конструктора и повторных находок на синтетических значениях."""
import tkinter as tk
import unittest
from typing import List
from unittest.mock import patch

from endohelper.ui.finding_builder import FindingBuilder
from endohelper.ui.finding_instances import FindingInstances


class FindingWindowsTest(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.root.destroy)
        self.root.update()
        self.saved: List[dict] = []
        self.builder = FindingBuilder(self.root, {"stomach": "Желудок"}, {}, {}, self.saved.append)

    def test_simple_field_settings(self):
        b = self.builder
        b.add_form()
        b.add_field()
        b.label_var.set("Место")
        b.type_var.set("Текст")
        self.root.update()
        self.assertFalse(b.key_entry.winfo_ismapped())
        self.assertFalse(b.options_entry.winfo_ismapped())
        b.type_var.set("Список выбора")
        b.advanced_button.invoke()
        self.root.update()
        self.assertTrue(b.options_entry.winfo_ismapped())
        self.assertTrue(b.key_entry.winfo_ismapped())
        b.key_var.set("site")
        b.options_var.set("Верх; Низ")
        b.advanced_button.invoke()
        b.insert_field_token()
        b.save()
        form = next(iter(self.saved[0]["stomach"].values()))
        self.assertEqual(form["description"], "[site]")
        self.assertEqual(form["fields"][0]["options"], ["Верх", "Низ"])

    def test_create_copy_and_save(self):
        b = self.builder
        b.add_form()
        b.name_var.set("Наблюдение")
        b.add_field()
        b.label_var.set("Форма")
        b.insert_field_token()
        b.copy_form()
        b.name_var.set("Копия")
        b.label_var.set("Иная форма")
        b.save()
        forms = self.saved[0]["stomach"]
        first = forms["Наблюдение"]
        self.assertEqual(first["fields"][0]["label"], "Форма")
        self.assertEqual(first["description"], "[" + first["fields"][0]["key"] + "]")
        self.assertEqual(forms["Копия"]["fields"][0]["label"], "Иная форма")

    def test_example_reopen_cancel_edit_and_remove(self):
        self.builder.add_example()
        self.builder.save()
        form = self.saved[0]["stomach"]["Полип"]
        saved: List[List[dict]] = []
        w = FindingInstances(self.root, "Полип", form, [], saved.append)
        w._apply()
        self.assertFalse(saved)
        for key, value in {"count": "1", "site": "в теле желудка", "size": "5"}.items():
            w.variables[key].set(value)
        w._add()
        for key, value in {"count": "3", "site": "в дне желудка", "size": "4"}.items():
            w.variables[key].set(value)
        w._apply()
        original = saved[0]
        self.assertEqual([row["size"] for row in original], ["5", "4"])
        w = FindingInstances(self.root, "Полип", form, original, saved.append)
        self.assertEqual(w.variables["size"].get(), "5")
        w.variables["size"].set("9")
        w._delete()
        w.destroy()
        self.assertEqual([row["size"] for row in original], ["5", "4"])
        self.assertEqual(len(saved), 1)
        w = FindingInstances(self.root, "Полип", form, original, saved.append)
        w._delete()
        w.variables["size"].set("6")
        w._apply()
        self.assertEqual([row["size"] for row in saved[-1]], ["6"])
        w = FindingInstances(self.root, "Полип", form, saved[-1], saved.append)
        w._delete()
        w._apply()
        self.assertEqual(saved[-1], [])

    def test_parameters_mode_new_form(self):
        self.builder.destroy()
        saved: List[dict] = []
        b = FindingBuilder(self.root, {"stomach": "Желудок"}, {}, {},
                           saved.append, parameters=True)
        b.add_form()
        b.name_var.set("Отмеченный")
        b.save()
        form = saved[0]["stomach"]["Отмеченный"]
        self.assertEqual(form["action"], "append")
        self.assertEqual(form["fields"][0]["type"], "check")
        self.assertEqual(form["fields"][0]["key"], "value")
        self.assertEqual(form["description"], "[value]")

    def test_invalid_template_stays_open(self):
        self.builder.add_example()
        self.builder.desc_text.insert("end", "[нет_поля]")
        with patch("tkinter.messagebox.showerror") as warning:
            self.builder.save()
        warning.assert_called_once()
        self.assertFalse(self.saved)
        self.assertTrue(self.builder.winfo_exists())

    def test_edit_label_preserves_choice_items(self):
        self.builder.destroy()
        field = {"key": "site", "label": "Место", "type": "choice",
                 "options": ["А; Б", "В"]}
        forms = {"stomach": {"Вариант": {"fields": [field], "description": "[site]"}}}
        b = FindingBuilder(self.root, {"stomach": "Желудок"}, forms, {}, self.saved.append)
        b.label_var.set("Расположение")
        b.required_var.set(True)
        b.save()
        saved = self.saved[0]["stomach"]["Вариант"]["fields"][0]
        self.assertEqual(saved, dict(field, label="Расположение", required=True))

    def test_copy_preserves_absent_optional_templates(self):
        self.builder.destroy()
        field = {"key": "value", "label": "Пример", "type": "check"}
        for parameters, template in (
                (False, {"description": "[value]"}),
                (True, {"action": "conclusion", "conclusion": "[value]"})):
            with self.subTest(parameters=parameters):
                original = dict(template, fields=[field])
                forms = {"stomach": {"Пример": original}}
                b = FindingBuilder(self.root, {"stomach": "Желудок"}, forms, {},
                                   self.saved.append, parameters=parameters)
                b.copy_form()
                b.name_var.set("Копия")
                b.save()
                self.assertEqual(self.saved[-1]["stomach"],
                                 {"Пример": original, "Копия": original})

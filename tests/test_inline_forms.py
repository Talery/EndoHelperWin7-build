import json
import unittest

from endohelper.core.exam_parameters import apply_parameters, render_parameter
from endohelper.core.finding_forms import render_row
from endohelper.core.inline_forms import build_form, number_span, validate_target


class InlineFormsTest(unittest.TestCase):
    def test_target_must_be_unique_and_include_the_whole_number(self):
        for text, phrase in [("До 10,2 см", "0,2 см"), ("До 0,25 см", "До 0,2"),
                             ("До 0,2 см", "2"), ("До 0,2 см", "До 0"),
                             ("1 и 1", "1"), ("Есть 5 см", "3 см")]:
            with self.subTest(text=text, phrase=phrase), self.assertRaises(ValueError):
                validate_target(text, phrase, numeric=True)
        validate_target("Размер 0,2 см.", "0,2", numeric=True)
        validate_target("Размер 0,2 см.", "Размер 0,2 см", numeric=True)
        validate_target("Описание.", "Описание", numeric=False)

    def test_number_span(self):
        self.assertEqual(number_span("Размер 1,5 см."), (7, 10))
        self.assertEqual(number_span("Размер 1.5 см."), (7, 10))
        self.assertEqual(number_span("Код S2 и 3."), (9, 10))
        self.assertIsNone(number_span("Без чисел."))
        self.assertIsNone(number_span("Числа 1 и 2."))
        self.assertIsNone(number_span("Код S2."))
        self.assertIsNone(number_span("Диапазон 5-7."))
        self.assertIsNone(number_span("Диапазон 5 – 7."))
        self.assertIsNone(number_span("Дата 12.05.2026."))
        self.assertIsNone(number_span("Дробь 1/2."))
        self.assertEqual(number_span("1,2."), (0, 3))
        with self.assertRaises(ValueError):
            number_span(None)

    def test_empty_or_templated_input_is_not_saved(self):
        for description, conclusion in [("", ""), ("   ", ""), ("Фраза", "[note]")]:
            with self.assertRaises(ValueError):
                build_form("finding", "Текст", description=description, conclusion=conclusion)

    def test_finding_note_form_and_literal_phrase(self):
        form = build_form("finding", "", description="Эрозия до 0,5 см.",
                          conclusion="Эрозия.")
        self.assertEqual(form["fields"], [{"key": "note", "label": "Заметка", "type": "text"}])
        self.assertEqual(render_row(form, {"note": ""}), ("Эрозия до 0,5 см.", "Эрозия."))
        self.assertEqual(render_row(form, {"note": "по стенке"}),
                         ("Эрозия до 0,5 см. по стенке", "Эрозия."))
        self.assertIn("[дно]", render_row(form, {"note": "[дно]"})[0])
        with self.assertRaises(ValueError):
            build_form("finding", "", description="Текст [note].")

    def test_finding_variable_number_cm_and_plain(self):
        form = build_form("finding", "", description="Полип 1,2 см.", variable=True,
                          conclusion="Полип.")
        field = form["fields"][0]
        self.assertEqual((field["key"], field["label"], field["type"], field["required"]),
                         ("cm", "Размер, см", "number", True))
        self.assertEqual(form["description"], "Полип [cm] см.")
        self.assertEqual(render_row(form, {"cm": "2"}), ("Полип 2 см.", "Полип."))
        with self.assertRaises(ValueError):
            render_row(form, {"cm": ""})
        plain = build_form("finding", "", description="Полип 2 мм", variable=True)
        self.assertEqual(plain["fields"][0]["key"], "number")
        self.assertEqual(plain["fields"][0]["label"], "Число")
        self.assertEqual(render_row(plain, {"number": "3"}), ("Полип 3 мм", ""))
        for desc in ("Полип без числа", "Полип 1 и 2 см"):
            with self.subTest(desc=desc), self.assertRaises(ValueError):
                build_form("finding", "", description=desc, variable=True)

    def test_toggle_and_template_apply_append(self):
        toggle = build_form("toggle", "", description="Дополнительно.",
                            conclusion="Вывод.")
        self.assertEqual(render_parameter(toggle, {"flag": "1"}),
                         ("Дополнительно.", "Вывод."))
        template = build_form("template", "", description="Шаблон.", conclusion="Игнор.")
        self.assertEqual(template["conclusion"], "")
        forms = {"t": toggle, "s": template}
        params = {"__exam__": {k: json.dumps({"flag": "1"}) for k in forms}}
        text, concl = apply_parameters("Основа.", forms, params)
        self.assertEqual(text, "Основа. Дополнительно. Шаблон.")
        self.assertEqual(concl, "Вывод.")

    def test_replace_parameter(self):
        form = build_form("replace", "Старая фраза", options="Тело\n\n  [Дно]  \n")
        self.assertEqual((form["action"], form["target"]), ("phrase", "Старая фраза"))
        field = form["fields"][0]
        self.assertEqual((field["type"], field["key"], field["required"]),
                         ("choice", "choice", True))
        self.assertEqual(field["options"], ["Тело", "[Дно]"])
        self.assertEqual(form["description"], "[choice]")
        self.assertEqual(render_parameter(form, {"choice": "[Дно]"}), ("[Дно]", ""))
        text, _ = apply_parameters("Старая фраза", {"r": form},
                                   {"__exam__": {"r": json.dumps({"choice": "Тело"})}})
        self.assertEqual(text, "Тело")
        for options in ("", " \n "):
            with self.subTest(options=options), self.assertRaises(ValueError):
                build_form("replace", "Фраза", options=options)
        with self.assertRaises(ValueError):
            build_form("replace", "Фраза", options="Тело\nТело")
        with self.assertRaises(ValueError):
            build_form("replace", "", options="Тело")

    def test_number_parameter_preserves_units(self):
        form = build_form("number", "Эрозия 1,5 см.")
        self.assertEqual((form["action"], form["target"]), ("phrase", "Эрозия 1,5 см."))
        self.assertEqual(form["fields"][0]["type"], "check")
        field = form["fields"][1]
        self.assertEqual((field["key"], field["label"], field["type"], field["required"]),
                         ("cm", "Размер, см", "number", True))
        self.assertEqual(form["description"], "Эрозия [cm] см.")
        values = {"flag": "1", "cm": "2"}
        self.assertEqual(render_parameter(form, values), ("Эрозия 2 см.", ""))
        text, _ = apply_parameters("Эрозия 1,5 см.", {"n": form},
                                   {"__exam__": {"n": json.dumps(values)}})
        self.assertEqual(text, "Эрозия 2 см.")
        plain = build_form("number", "Полип 2 мм")
        self.assertEqual(plain["fields"][1]["key"], "number")
        self.assertEqual(plain["fields"][1]["label"], "Число")
        self.assertEqual(plain["description"], "Полип [number] мм")
        text, _ = apply_parameters("Полип 2 мм", {"n": plain}, {"__exam__": {
            "n": json.dumps({"flag": "1", "number": "3"})}})
        self.assertEqual(text, "Полип 3 мм")
        with self.assertRaises(ValueError):
            build_form("number", "Без числа")
        with self.assertRaises(ValueError):
            build_form("number", "Текст [x] 2 см")

    def test_unknown_kind_and_errors(self):
        with self.assertRaises(ValueError):
            build_form("unknown", "текст")
        with self.assertRaises(ValueError):
            build_form("finding", "", description="[без поля]")
        with self.assertRaises(ValueError):
            build_form("toggle", "", description="")


if __name__ == "__main__":
    unittest.main()

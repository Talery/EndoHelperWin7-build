"""Проверки правил конструктора без Tk."""
import unittest

from endohelper.core.finding_builder_rules import parse_options, preview_form, suggest_key
from endohelper.core.finding_forms import validate_form


class FindingBuilderRulesTest(unittest.TestCase):
    def test_suggest_key(self):
        for label, expected in (("  Ёж, Щука__X ", "ezh_schuka_x"),
                                ("3 мм", "p_3_mm"), ("---", "field")):
            with self.subTest(label=label):
                key = suggest_key(label, {})
                self.assertEqual(key, expected)
                field = {"key": key, "label": label, "type": "text"}
                validate_form({"fields": [field], "description": f"[{key}]"})

    def test_key_collisions_exclude_only_the_current_field(self):
        current = {"key": "Site"}
        form = {"fields": [current, {"key": "SITE_2"}]}
        self.assertEqual(suggest_key("Site", form, current), "site")
        self.assertEqual(suggest_key("Site", form, dict(current)), "site_3")

    def test_parse_options_keeps_errors_for_validation(self):
        self.assertEqual(parse_options(" А ; Б \r\n В ;; "), ["А", "Б", "В"])
        for raw in ("; А", "А;;Б", "А; А", "; "):
            with self.subTest(raw=raw):
                field = {"key": "site", "label": "Место", "type": "choice",
                         "options": parse_options(raw)}
                with self.assertRaises(ValueError):
                    validate_form({"fields": [field], "description": "[site]"})

    def test_preview_uses_field_types_and_size_hint(self):
        form = {
            "fields": [
                {"key": "site", "label": "Место", "type": "choice", "options": ["А", "Б"]},
                {"key": "n", "label": "Число", "type": "number"},
                {"key": "d", "label": "Размер", "type": "number"},
                {"key": "cm", "label": "Длина", "type": "number"},
                {"key": "note", "label": "Примечание", "type": "text"},
                {"key": "flag", "label": "Есть", "type": "check"},
            ],
            "description": "[site] [n] [d] [cm] [note]",
            "conclusion": "[?flag][flag][/flag]",
        }
        self.assertEqual(preview_form(form), ("А 1 0,5 0,5 текст", "Есть"))

    def test_preview_draft_and_conclusion_only_parameter(self):
        self.assertEqual(preview_form({"fields": []}), ("", ""))
        form = {"fields": [{"key": "value", "label": "Пример", "type": "check"}],
                "action": "conclusion", "conclusion": "[value]"}
        self.assertEqual(preview_form(form, parameters=True), ("", "Пример"))
        with self.assertRaises(ValueError):
            preview_form(dict(form, conclusion="[unknown]"), parameters=True)

import tempfile
import unittest
from pathlib import Path

from endohelper.core.finding_forms import (
    decode_rows, encode_rows, load_forms, render_row,
    render_rows, save_forms, validate_form)

FIELD = {"key": "site", "label": "Локализация", "type": "choice",
         "options": ["Тело", "Желудок"], "required": True}
FORM = {"fields": [FIELD,
                   {"key": "size", "label": "Размер", "type": "number"},
                   {"key": "note", "label": "Описание", "type": "text"},
                   {"key": "polyp", "label": "Полип", "type": "check"}],
        "description": "Локализация: [site]. [?note]Описание: [note]. "
                       "[/note]Тип: [polyp]",
        "conclusion": "Заключение: [site]"}


class FindingFormsTest(unittest.TestCase):
    def test_validate_forms(self):
        validate_form(FORM)
        bad_fields = [
            {"key": "1site", "label": "A", "type": "choice",
             "options": ["A"]},
            {"key": "a b", "label": "A", "type": "text"},
            {"key": "a", "label": "A", "type": "unknown"},
            {"key": "a", "label": "A", "type": "text", "options": ["1"]},
            {"key": "a", "label": "A", "type": "choice"},
        ]
        bad = [{"fields": [f], "description": "x"} for f in bad_fields]
        bad.append({"fields": [], "description": ""})
        bad.append({"fields": [FIELD, FIELD], "description": "x"})
        for form in bad:
            with self.subTest(form=form), self.assertRaises(ValueError):
                validate_form(form)

    def test_render_row_and_preview(self):
        values = {"site": "Тело", "size": "1,5", "note": "эрозия",
                  "polyp": "1"}
        self.assertEqual(render_row(FORM, values),
                         ("Локализация: Тело. Описание: эрозия. "
                          "Тип: Полип", "Заключение: Тело"))
        desc, _ = render_row(FORM, dict(values, note="", polyp=""))
        self.assertNotIn("Описание", desc)
        self.assertNotIn("Полип", desc)
        with self.assertRaises(ValueError):
            render_row(FORM, {"site": ""})
        self.assertEqual(len(render_row(FORM, {"site": ""}, preview=True)), 2)

    def test_count_rows(self):
        form = dict(FORM, conclusion="",
                    description="Найдено [size|полип|полипа|полипов]")
        for n, word in [(1, "1 полип"), (2, "2 полипа"), (5, "5 полипов"),
                        (11, "11 полипов"), (21, "21 полип"), (112, "112 полипов")]:
            row = {"site": "Тело", "size": str(n), "note": "", "polyp": ""}
            rows = [row]
            desc, concl = render_rows(form, {"__rows": encode_rows(rows)})
            self.assertIn(word, desc)
            self.assertEqual(concl, "")
        self.assertEqual(render_rows(form, {}), ("", ""))

    def test_rows_codec_and_join(self):
        self.assertEqual(decode_rows({}), [])
        rows = [{"site": "Тело", "note": "x"}] * 2
        self.assertEqual(decode_rows({"__rows": encode_rows(rows)}), rows)
        form = dict(FORM, description="[site]", conclusion="[note]")
        desc, concl = render_rows(form, {"__rows": encode_rows(rows)})
        self.assertEqual((desc, concl), ("Тело Тело", "x x"))

    def test_storage_isolation_and_corrupt_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            p1 = {"stomach": {"Форма": FORM}}
            p2 = {"duodenum": {"Другая": dict(FORM, description="[size]")}}
            save_forms(base, "p1", p1)
            save_forms(base, "p2", p2)
            self.assertEqual(load_forms(base, "p1"), p1)
            save_forms(base, "p1", {"esophagus": {"Ф": FORM}})
            self.assertEqual(load_forms(base, "p2"), p2)
            path = base / "finding_forms.json"
            path.write_text("{broken", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_forms(base, "p1")
            with self.assertRaises(ValueError):
                save_forms(base, "p1", p1)
            self.assertEqual(path.read_text(encoding="utf-8"), "{broken")

    def test_invalid_templates_and_literal_input(self):
        for token in ("[unknown]", "[?site]", "[/site]", "[size|a|b]",
                      "[?size][?site]a[/site][/size]", "[site|a|b|c]", "[site"):
            with self.subTest(token=token), self.assertRaises(ValueError):
                validate_form(dict(FORM, description=token))
        literal = "[site] [?note]строка[/note]"
        desc, _ = render_row(FORM, {"site": "Тело", "note": literal})
        self.assertIn(literal, desc)
        for bad in ({"size": "nan"}, {"site": "нет"}, {"polyp": "yes"}):
            with self.assertRaises(ValueError):
                render_row(FORM, dict({"site": "Тело"}, **bad))

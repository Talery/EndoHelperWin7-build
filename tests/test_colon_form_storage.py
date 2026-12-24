import json
import tempfile
import unittest
from pathlib import Path

from endohelper.core.colon_findings import colon_forms
from endohelper.core.finding_forms import load_forms, save_forms

FORM = {"fields": [{"key": "note", "label": "Описание", "type": "text"}],
        "description": "Описание: [note]", "conclusion": "[note]"}


class ColonFormStorageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.path = self.dir / "finding_forms.json"
        self.defaults = colon_forms()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, data):
        self.path.write_text(json.dumps(data, ensure_ascii=False),
                             encoding="utf-8")

    def test_load_does_not_write_and_adds_defaults(self):
        self.write({"version": 1, "profiles": {"colonoscopy": {}}})
        before = self.path.read_bytes()
        forms = load_forms(str(self.dir), "colonoscopy")
        self.assertEqual(self.path.read_bytes(), before)
        for section, items in self.defaults.items():
            for name in items:
                self.assertIn(name, forms[section])

    def test_author_forms_have_priority_casefold(self):
        section = next(iter(self.defaults))
        name = next(iter(self.defaults[section]))
        custom = dict(FORM, description="Своя форма: [note]")
        self.write({"version": 1, "profiles": {
            "colonoscopy": {section: {name.lower(): custom}}}})
        forms = load_forms(str(self.dir), "colonoscopy")
        self.assertEqual(forms[section][name.lower()], custom)
        other = [n for n in self.defaults[section]
                 if n.casefold() != name.casefold()]
        for n in other:
            self.assertIn(n, forms[section])

    def test_save_marks_colon_and_keeps_rename_delete(self):
        section = next(iter(self.defaults))
        names = list(self.defaults[section])
        edited = dict(self.defaults[section])
        renamed = edited.pop(names[0])
        edited["Новая находка"] = renamed
        if len(names) > 1:
            edited.pop(names[1])
        save_forms(str(self.dir), "colonoscopy", {section: edited})
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertIs(data["colon_defaults_v1"], True)
        self.assertEqual(data["version"], 1)
        forms = load_forms(str(self.dir), "colonoscopy")
        self.assertIn("Новая находка", forms[section])
        self.assertNotIn(names[0], forms[section])
        if len(names) > 1:
            self.assertNotIn(names[1], forms[section])

    def test_ordinary_module_name_is_not_offered_to_builder(self):
        forms = load_forms(str(self.dir), "colonoscopy", reserved={"esophagus": {"ЯЗВЫ"}})
        self.assertNotIn("Язвы", forms["esophagus"])
        self.assertIn("Язвы", forms["stomach"])
        self.assertFalse(self.path.exists())

    def test_other_profiles_unchanged(self):
        other = {"stomach": {"Авторская": FORM}}
        self.write({"version": 1, "profiles": {
            "gastroscopy": other, "colonoscopy": {}}})
        forms = load_forms(str(self.dir), "gastroscopy")
        self.assertEqual(forms, other)
        save_forms(str(self.dir), "gastroscopy", other)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertNotIn("colon_defaults_v1", data)
        self.assertEqual(data["profiles"]["gastroscopy"], other)
        self.assertEqual(load_forms(str(self.dir), "colonoscopy")
                         .get("stomach", {}).get("Авторская"), None)


if __name__ == "__main__":
    unittest.main()

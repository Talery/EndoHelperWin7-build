import json
import os
import tempfile
import unittest

from endohelper.core import classifications as cl
from endohelper.core import exam_parameters as ep


def form(action="append", **kw):
    data = {
        "fields": [{"type": "choice", "key": "grade", "label": "Степень",
                    "options": ["A", "B"]}],
        "description": "Класс [grade].",
        "conclusion": "Заключение [grade].",
        "action": action,
    }
    data.update(kw)
    return data


class ClassificationsTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.dir = self.td.name

    def test_store_isolation_and_reload(self):
        cl.save_classifications(self.dir, "gastroscopy",
                                {"esophagus": {"Лос-Анджелес": form()}})
        cl.save_classifications(self.dir, "colonoscopy",
                                {"stomach": {"JNET": form()}})
        self.assertEqual(cl.load_classifications(self.dir, "gastroscopy"),
                         {"esophagus": {"Лос-Анджелес": form()}})
        self.assertEqual(cl.load_classifications(self.dir, "colonoscopy"),
                         {"stomach": {"JNET": form()}})
        self.assertEqual(cl.load_classifications(self.dir, "none"), {})
        with open(os.path.join(self.dir, "classifications.json"), encoding="utf-8") as stream:
            self.assertEqual(json.load(stream)["version"], 1)

    def test_corrupt_and_validation(self):
        path = os.path.join(self.dir, "classifications.json")
        for content in ("{bad", "[]", '{"version":2,"profiles":{}}',
                        '{"version":1,"profiles":{"p":{"bad":{}}}}'):
            with open(path, "w", encoding="utf-8") as stream:
                stream.write(content)
            with self.assertRaises(ValueError):
                cl.load_classifications(self.dir, "p")
        bad_names = ("", "__x", " x", "x ", "x[y]", "Имя", "имя")
        for name in bad_names:
            with self.assertRaises(ValueError):
                cl.save_classifications(self.dir, "p", {"esophagus": {name: form()}})
        with self.assertRaises(ValueError):
            cl.save_classifications(self.dir, "p",
                                    {"esophagus": {"Имя": form(), "имя": form()}})
        with self.assertRaises(ValueError):
            cl.validate_classification(form("phrase"))

    def test_apply_uses_separate_state_key(self):
        forms = {"Классификация": form(description="Класс [grade].",
                                       conclusion="Вывод [grade].")}
        params = {
            "__exam__": {"Другой": json.dumps({"grade": "A"})},
            "__classifications__": {
                "Классификация": json.dumps({"grade": "B"}),
            },
        }
        active = cl.active_classifications(forms, params)
        self.assertEqual(active[0][1], {"grade": "B"})
        self.assertEqual(cl.active_classifications(forms, {"__exam__": {}}), [])
        text, conclusion = cl.apply_classifications("Описание.", forms, params)
        self.assertEqual(text, "Описание. Класс B.")
        self.assertEqual(conclusion, "Вывод B.")
        self.assertEqual(ep.apply_parameters("Описание.", {},
                                             {"__classifications__": params["__classifications__"]})[0],
                         "Описание.")

    def test_apply_errors(self):
        forms = {"Классификация": form()}
        self.assertRaises(ValueError, cl.apply_classifications, "Текст", forms,
                          {"__classifications__": {"Классификация": "[]"}})
        self.assertRaises(ValueError, cl.apply_classifications, "Текст", forms,
                          {"__classifications__": {"Нет": "{}"}})
        self.assertRaises(ValueError, cl.apply_classifications, "Текст", forms,
                          {"__classifications__": {"Классификация": "{}"}})


if __name__ == "__main__":
    unittest.main()

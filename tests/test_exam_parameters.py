import json
import os
import tempfile
import unittest


from endohelper.core import exam_parameters as ep


def form(action="append", **kw):
    d = {"fields": [{"type": "check", "key": "flag", "label": "Флаг"}], "description": "Описание",
         "conclusion": "Заключение", "action": action}
    d.update(kw)
    return d


class ExamParametersTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.dir = self.td.name

    def test_store_isolation(self):
        ep.save_parameters(self.dir, "p1", {"esophagus": {"П": form()}})
        ep.save_parameters(self.dir, "p2", {"stomach": {"В": form("append")}})
        self.assertEqual(ep.load_parameters(self.dir, "p1"),
                         {"esophagus": {"П": form()}})
        self.assertIn("stomach", ep.load_parameters(self.dir, "p2"))
        self.assertEqual(ep.load_parameters(self.dir, "none"), {})

    def test_corrupt(self):
        path = os.path.join(self.dir, "exam_parameters.json")
        bad = ("{bad", "[]", '{"version":2,"profiles":{}}',
               '{"version":1,"profiles":{"p":{"bad":{}}}}')
        for content in bad:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            with self.assertRaises(ValueError):
                ep.load_parameters(self.dir, "p")

    def test_validation(self):
        ep.validate_parameter(form())
        self.assertRaises(ValueError, ep.validate_parameter, form("phrase"))
        ep.validate_parameter(form("phrase", target="старое"))
        self.assertRaises(ValueError, ep.validate_parameter,
                          form("append", target="x"))
        self.assertRaises(ValueError, ep.validate_parameter,
                          form("conclusion", conclusion=""))
        b = form()
        b["extra"] = 1
        self.assertRaises(ValueError, ep.validate_parameter, b)
        b = form()
        b["fields"] = [{"type": "text", "label": "Номер", "key": "n"}]
        self.assertRaises(ValueError, ep.validate_parameter, b)
        b = form()
        b["action"] = "bad"
        self.assertRaises(ValueError, ep.validate_parameter, b)

    def test_active(self):
        forms = {"b": form(), "a": form()}
        active = ep.active_parameters(forms, {"__exam__": {"b": json.dumps({"flag": "1"})}})
        self.assertEqual([v for _, v in active], [{"flag": "1"}])
        self.assertEqual(ep.active_parameters(forms, {}), [])
        self.assertRaises(ValueError, ep.active_parameters, forms,
                          {"__exam__": {"x": "{}"}})
        self.assertRaises(ValueError, ep.active_parameters, forms,
                          {"__exam__": {"b": "{bad"}})
        self.assertRaises(ValueError, ep.active_parameters, forms,
                          {"__exam__": {"b": "[]"}})

    def test_render_and_apply(self):
        forms = {"p": form("paragraph", description="Абзац", conclusion=""),
                 "ph": form("phrase", target="Фраза", description="Новая", conclusion=""),
                 "ap": form("append", description="Доп", conclusion=""),
                 "c": form("conclusion", description="", conclusion="Вывод")}
        exam = {k: json.dumps({"flag": "1"}) for k in forms}
        text, concl = ep.apply_parameters(
            "Старый\n\nФраза Хвост", forms, {"__exam__": exam})
        self.assertEqual(text, "Абзац\n\nНовая Хвост Доп")
        self.assertEqual(concl, "Вывод")
        self.assertEqual(ep.render_parameter(form("conclusion"), {"flag": "1"})[0], "")

    def test_apply_errors(self):
        forms = {"p1": form("paragraph"), "p2": form("paragraph")}
        exam = {k: json.dumps({"flag":"1"}) for k in forms}
        self.assertRaises(ValueError, ep.apply_parameters, "т", forms,
                          {"__exam__": exam})
        forms = {"ph": form("phrase", target="x")}
        self.assertRaises(ValueError, ep.apply_parameters, "x x", forms,
                          {"__exam__": {"ph": json.dumps({"flag":"1"})}})

    def test_incomplete_and_tst(self):
        params = {"__exam__": {"__incomplete__": json.dumps(
            {"level": "сигмовидной кишки", "reason": "Стеноз"})}}
        vals = ep.incomplete_values(params)
        self.assertEqual(vals, {"level": "сигмовидной кишки", "reason": "Стеноз"})
        self.assertIn("сигмовидной кишки", ep.incomplete_text(vals))
        self.assertEqual(ep.incomplete_values({}), {})
        self.assertRaises(ValueError, ep.incomplete_values,
                          {"__exam__": {"__incomplete__": "{bad"}})
        self.assertRaises(ValueError, ep.incomplete_values,
                          {"__exam__": {"__incomplete__": json.dumps({"level": "x"})}})
        old = ep.OLD_ACCESS
        res = ep.normalize_access({"Через ТСТ": old, "Другой": old})
        self.assertEqual(res["Через ТСТ"], ep.NEW_ACCESS)
        self.assertEqual(res["Другой"], old)
        custom = {"Через ТСТ": "Свой текст"}
        self.assertEqual(ep.normalize_access(custom), custom)
        self.assertRaises(ValueError, ep.normalize_access, [])


if __name__ == "__main__":
    unittest.main()

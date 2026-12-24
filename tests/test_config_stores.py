import json
import os
import tempfile
import unittest
from unittest import mock

from endohelper.config import replacements_store, settings_store


class TestConfigStores(unittest.TestCase):
    def test_load_settings_missing_and_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "settings.json")

            self.assertEqual(settings_store.load_settings(path), {})

            with open(path, "w", encoding="utf-8") as f:
                f.write("{bad json")
            self.assertEqual(settings_store.load_settings(path), {})

            with open(path, "w", encoding="utf-8") as f:
                json.dump(["not-a-dict"], f)
            self.assertEqual(settings_store.load_settings(path), {})

    def test_save_and_load_settings_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "settings.json")
            data = {
                "excel_path": r"D:\data.xlsx",
                "template_path": r"D:\template.docx",
                "consent_template_path": r"D:\consent.docx",
                "ignore_empty": True,
                "sheet_name": "Sheet1",
            }
            settings_store.save_settings(data, path)
            self.assertEqual(settings_store.load_settings(path), data)

    def test_save_settings_returns_false_on_write_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "settings.json")
            with mock.patch("endohelper.config.settings_store.atomic_write_json", side_effect=OSError("boom")):
                self.assertFalse(settings_store.save_settings({"excel_path": "x"}, path))

    def test_load_settings_normalizes_known_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "settings.json")
            raw = {
                "excel_path": 123,
                "consent_template_path": "  D:/consent.docx  ",
                "ignore_empty": "yes",
                "auto_conclusion": "0",
                "conclusion_dragdrop_enabled": "0",
                "sheet_name": "  Sheet  ",
                "conclusion_item_priority": {
                    " Атрофия. ": "2",
                    "Гастрит": 0,
                    "bad": -1,
                    "x": "not-int",
                    "": 1,
                },
                "column_mapping": {
                    " fio ": " Name ",
                    "": "skip",
                    "k2": None,
                },
                "column_start_cells": {
                    "date": " a5 ",
                    " study ": "b10",
                    "": "C1",
                },
                "hotkeys_map": {
                    "save_tab": "Ctrl+Q",
                    "save_all": "bad",
                },
                "operation_table_sources": [
                    {
                        "id": " gastro_main ",
                        "title": " Гастро ",
                        "excel_path": "D:/gastro.xlsx",
                        "sheet_name": "Лист1",
                        "use_active_sheet": "1",
                        "column_mapping": {" study_no ": " № "},
                        "column_start_cells": {"study_no": " a5 "},
                    },
                    {
                        "id": "gastro_main",
                        "title": "dup",
                    },
                ],
                "operation_default_table_source_id": "gastro_main",
                "custom": {"keep": "value"},
            }
            with open(path, "w", encoding="utf-8") as f:
                json.dump(raw, f)

            loaded = settings_store.load_settings(path)
            self.assertEqual(loaded["excel_path"], "123")
            self.assertEqual(loaded["consent_template_path"], "D:/consent.docx")
            self.assertTrue(loaded["ignore_empty"])
            self.assertFalse(loaded["auto_conclusion"])
            self.assertFalse(loaded["conclusion_dragdrop_enabled"])
            self.assertEqual(loaded["sheet_name"], "Sheet")
            self.assertEqual(loaded["conclusion_item_priority"], {"атрофия": 2, "гастрит": 0})
            self.assertEqual(loaded["column_mapping"], {"fio": "Name"})
            self.assertEqual(loaded["column_start_cells"], {"date": "A5", "study": "B10"})
            self.assertIn("save_tab", loaded["hotkeys_map"])
            self.assertEqual(loaded["operation_default_table_source_id"], "gastro_main")
            self.assertEqual(len(loaded["operation_table_sources"]), 1)
            self.assertEqual(
                loaded["operation_table_sources"][0],
                {
                    "id": "gastro_main",
                    "title": "Гастро",
                    "excel_path": "D:/gastro.xlsx",
                    "sheet_name": "Лист1",
                    "use_active_sheet": True,
                    "column_mapping": {"study_no": "№"},
                    "column_start_cells": {"study_no": "A5"},
                },
            )
            self.assertEqual(loaded["custom"], {"keep": "value"})

    def test_load_replacements_missing_and_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "replacements.json")

            self.assertEqual(replacements_store.load_replacements(path), ({}, {}, {}))

            with open(path, "w", encoding="utf-8") as f:
                f.write("{bad json")
            self.assertEqual(replacements_store.load_replacements(path), ({}, {}, {}))

            with open(path, "w", encoding="utf-8") as f:
                json.dump(["not-a-dict"], f)
            self.assertEqual(replacements_store.load_replacements(path), ({}, {}, {}))

            with open(path, "w", encoding="utf-8") as f:
                json.dump({"device": [], "doctor": {}, "nurse": "x"}, f)
            self.assertEqual(replacements_store.load_replacements(path), ({}, {}, {}))

    def test_save_and_load_replacements_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "replacements.json")
            device = {"A1": "X1"}
            doctor = {"Ivanov": "Ivanov I.I."}
            nurse = {"Petrova": "Petrova P.P."}

            replacements_store.save_replacements(device, doctor, nurse, path)
            self.assertEqual(
                replacements_store.load_replacements(path),
                (device, doctor, nurse),
            )

    def test_save_replacements_returns_false_on_write_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "replacements.json")
            with mock.patch("endohelper.config.replacements_store.atomic_write_json", side_effect=OSError("boom")):
                self.assertFalse(replacements_store.save_replacements({"A": "1"}, {}, {}, path))

    def test_load_replacements_normalizes_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "replacements.json")
            raw = {
                "device": {
                    " A1 ": " X1 ",
                    "": "skip",
                    2: "X2",
                    "N": None,
                },
                "doctor": ["bad"],
                "nurse": {" N1 ": 100},
            }
            with open(path, "w", encoding="utf-8") as f:
                json.dump(raw, f)

            payload = replacements_store.load_replacements_payload(path)
            self.assertEqual(payload["device"], {"A1": "X1", "2": "X2", "N": ""})
            self.assertEqual(payload["doctor"], {})
            self.assertEqual(payload["nurse"], {"N1": "100"})
            self.assertEqual(set(payload.keys()), {"device", "doctor", "nurse"})


if __name__ == "__main__":
    unittest.main()

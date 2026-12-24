import json
import os
import tempfile
import unittest

from endohelper.config.settings_store import load_settings, normalize_settings, save_settings


class TestSettingsStore(unittest.TestCase):
    def test_normalize_settings_discards_last_study_no_and_keeps_other_keys(self):
        normalized = normalize_settings(
            {
                "excel_path": " D:\\data.xlsx ",
                "last_study_no": "42",
                "custom_key": {"a": 1},
            }
        )

        self.assertNotIn("last_study_no", normalized)
        self.assertEqual(normalized["excel_path"], "D:\\data.xlsx")
        self.assertEqual(normalized["custom_key"], {"a": 1})

    def test_load_and_save_settings_discard_legacy_last_study_no(self):
        with tempfile.TemporaryDirectory() as root:
            path = os.path.join(root, "settings.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(
                    {"sheet_name": " Лист1 ", "last_study_no": "42", "custom_key": "keep"},
                    f,
                    ensure_ascii=False,
                )

            loaded = load_settings(path)
            self.assertNotIn("last_study_no", loaded)
            self.assertEqual(loaded["sheet_name"], "Лист1")
            self.assertEqual(loaded["custom_key"], "keep")

            self.assertTrue(
                save_settings(
                    {
                        "sheet_name": " Лист1 ",
                        "last_study_no": "42",
                        "custom_key": "keep",
                    },
                    path,
                )
            )
            with open(path, "r", encoding="utf-8") as f:
                saved = json.load(f)
            self.assertNotIn("last_study_no", saved)
            self.assertEqual(saved["sheet_name"], "Лист1")
            self.assertEqual(saved["custom_key"], "keep")


if __name__ == "__main__":
    unittest.main()

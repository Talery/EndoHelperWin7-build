import json
import os
import tempfile
import unittest
from unittest import mock

from endohelper.config import profile_store, replacements_store, settings_store


class TestAtomicPersistence(unittest.TestCase):
    def _list_tmp_files(self, base_dir: str):
        return [
            name
            for name in os.listdir(base_dir)
            if name.startswith(".endohelper_tmp_")
        ]

    def test_save_settings_keeps_original_file_when_replace_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "settings.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"excel_path": "old.xlsx"}, f, ensure_ascii=False)

            with mock.patch("endohelper.config.atomic_io.os.replace", side_effect=OSError("replace failed")):
                settings_store.save_settings({"excel_path": "new.xlsx"}, path)

            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            self.assertEqual(loaded.get("excel_path"), "old.xlsx")
            self.assertEqual(self._list_tmp_files(tmp), [])

    def test_save_replacements_keeps_original_file_when_replace_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "replacements.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"device": {"A": "old"}, "doctor": {}, "nurse": {}}, f, ensure_ascii=False)

            with mock.patch("endohelper.config.atomic_io.os.replace", side_effect=OSError("replace failed")):
                replacements_store.save_replacements({"A": "new"}, {}, {}, path)

            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            self.assertEqual(loaded.get("device", {}).get("A"), "old")
            self.assertEqual(self._list_tmp_files(tmp), [])

    def test_save_profile_state_keeps_original_file_when_replace_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "profile_state.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"active_profile": "gastroscopy"}, f, ensure_ascii=False)

            with mock.patch("endohelper.config.atomic_io.os.replace", side_effect=OSError("replace failed")):
                profile_store.save_active_profile("colonoscopy", path)

            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            self.assertEqual(loaded.get("active_profile"), "gastroscopy")
            self.assertEqual(self._list_tmp_files(tmp), [])


if __name__ == "__main__":
    unittest.main()


import json
import os
import tempfile
import unittest

from endohelper.config.profile_store import load_active_profile, save_active_profile
from endohelper.core.services.profile_service import DEFAULT_PROFILE_ID, PROFILE_COLONOSCOPY


class TestProfileStore(unittest.TestCase):
    def test_load_missing_and_invalid_file_returns_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "profile_state.json")
            self.assertEqual(load_active_profile(path), DEFAULT_PROFILE_ID)

            with open(path, "w", encoding="utf-8") as f:
                f.write("{bad json")
            self.assertEqual(load_active_profile(path), DEFAULT_PROFILE_ID)

            with open(path, "w", encoding="utf-8") as f:
                json.dump(["bad"], f)
            self.assertEqual(load_active_profile(path), DEFAULT_PROFILE_ID)

    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "profile_state.json")
            saved = save_active_profile(PROFILE_COLONOSCOPY, path)
            self.assertEqual(saved, PROFILE_COLONOSCOPY)
            self.assertEqual(load_active_profile(path), PROFILE_COLONOSCOPY)

    def test_save_normalizes_invalid_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "profile_state.json")
            saved = save_active_profile("not-a-profile", path)
            self.assertEqual(saved, DEFAULT_PROFILE_ID)
            self.assertEqual(load_active_profile(path), DEFAULT_PROFILE_ID)


if __name__ == "__main__":
    unittest.main()

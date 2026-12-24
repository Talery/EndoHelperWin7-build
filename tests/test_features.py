import os
import unittest
from unittest import mock

from endohelper.features import get_feature_map, is_enabled, refresh_feature_map


class TestFeatures(unittest.TestCase):
    def tearDown(self):
        refresh_feature_map()

    def test_default_feature_map_contains_known_flags(self):
        with mock.patch.dict(os.environ, {"ENDOHELPER_FEATURES": ""}, clear=False):
            refresh_feature_map()
            data = get_feature_map()
        self.assertIn("engine_word_com", data)
        self.assertIn("bundle_import_export", data)
        self.assertIn("profile_operation", data)
        self.assertTrue(is_enabled("engine_word_com"))

    def test_env_override_applies_plus_and_minus(self):
        with mock.patch.dict(
            os.environ,
            {"ENDOHELPER_FEATURES": "-engine_word_com,+bundle_import_export,-hotkeys"},
            clear=False,
        ):
            refresh_feature_map()
            self.assertFalse(is_enabled("engine_word_com"))
            self.assertTrue(is_enabled("bundle_import_export"))
            self.assertFalse(is_enabled("hotkeys"))

    def test_unknown_feature_defaults_to_false(self):
        refresh_feature_map()
        self.assertFalse(is_enabled("non_existing_feature"))


if __name__ == "__main__":
    unittest.main()

import os
import tempfile
import unittest
from unittest import mock

from endohelper.features import refresh_feature_map
from endohelper.core.services.profile_service import (
    DEFAULT_SECTION_MODULE_FILES,
    DEFAULT_SECTION_TEMPLATE_FILES,
    DEFAULT_PROFILE_ID,
    PROFILE_BRONCHOSCOPY,
    PROFILE_COLONOSCOPY,
    PROFILE_GASTROSCOPY,
    PROFILE_OPERATION,
    available_profile_ids,
    get_profile,
    iter_profiles,
    normalize_profile_id,
    ensure_profile_storage_paths,
    resolve_legacy_profile_paths,
    resolve_profile_paths,
    resolve_section_module_files,
    resolve_section_template_files,
)


class TestProfileService(unittest.TestCase):
    def setUp(self):
        refresh_feature_map()

    def tearDown(self):
        refresh_feature_map()

    def test_normalize_profile_id(self):
        self.assertEqual(normalize_profile_id(PROFILE_GASTROSCOPY), PROFILE_GASTROSCOPY)
        self.assertEqual(normalize_profile_id("  COLONOSCOPY "), PROFILE_COLONOSCOPY)
        self.assertEqual(normalize_profile_id("unknown"), DEFAULT_PROFILE_ID)
        self.assertEqual(normalize_profile_id(""), DEFAULT_PROFILE_ID)

    def test_iter_profiles_order_and_ids(self):
        ids = [spec.profile_id for spec in iter_profiles()]
        self.assertEqual(
            ids,
            [PROFILE_GASTROSCOPY, PROFILE_COLONOSCOPY, PROFILE_BRONCHOSCOPY, PROFILE_OPERATION],
        )

    def test_feature_flag_hides_profile(self):
        with mock.patch.dict(os.environ, {"ENDOHELPER_FEATURES": "-profile_colonoscopy"}, clear=False):
            refresh_feature_map()
            ids = [spec.profile_id for spec in iter_profiles()]
            self.assertNotIn(PROFILE_COLONOSCOPY, ids)
            self.assertNotIn(PROFILE_COLONOSCOPY, available_profile_ids())
            self.assertEqual(normalize_profile_id(PROFILE_COLONOSCOPY), PROFILE_GASTROSCOPY)

    def test_get_profile_contains_section_titles(self):
        spec = get_profile(PROFILE_BRONCHOSCOPY)
        self.assertIn("esophagus", spec.section_titles)
        self.assertIn("stomach", spec.section_titles)
        self.assertIn("duodenum", spec.section_titles)
        self.assertIn("esophagus", spec.section_placeholders)
        self.assertIn("stomach", spec.section_placeholders)
        self.assertIn("duodenum", spec.section_placeholders)
        self.assertTrue(spec.button_label)
        self.assertTrue(spec.protocol_title)
        self.assertEqual(spec.visible_sections, ("esophagus", "stomach"))
        self.assertEqual(spec.section_titles["duodenum"], "")
        self.assertIsInstance(spec.section_placeholders["stomach"], tuple)
        self.assertIn("esophagus", spec.section_template_files)
        self.assertIn("esophagus", spec.section_module_files)
        self.assertEqual(spec.mode_kind, "endoscopy")

    def test_operation_profile_mode_kind_and_visibility(self):
        spec = get_profile(PROFILE_OPERATION)
        self.assertEqual(spec.mode_kind, "operation")
        self.assertEqual(spec.visible_sections, ())

    def test_resolve_section_template_files(self):
        gastro = resolve_section_template_files(PROFILE_GASTROSCOPY)
        self.assertEqual(gastro, DEFAULT_SECTION_TEMPLATE_FILES)

        colono = resolve_section_template_files(PROFILE_COLONOSCOPY)
        self.assertEqual(colono["esophagus"], "rectum.txt")
        self.assertEqual(colono["stomach"], "colon.txt")
        self.assertEqual(colono["duodenum"], "terminal_section.txt")

        broncho = resolve_section_template_files(PROFILE_BRONCHOSCOPY)
        self.assertEqual(broncho["esophagus"], "trachea.txt")
        self.assertEqual(broncho["stomach"], "main_segmental_bronchi.txt")

    def test_resolve_section_module_files(self):
        gastro = resolve_section_module_files(PROFILE_GASTROSCOPY)
        self.assertEqual(gastro, DEFAULT_SECTION_MODULE_FILES)

        colono = resolve_section_module_files(PROFILE_COLONOSCOPY)
        self.assertEqual(colono["esophagus"], "rectum_modules.json")
        self.assertEqual(colono["stomach"], "colon_modules.json")
        self.assertEqual(colono["duodenum"], "terminal_section_modules.json")

        broncho = resolve_section_module_files(PROFILE_BRONCHOSCOPY)
        self.assertEqual(broncho["esophagus"], "trachea_modules.json")
        self.assertEqual(broncho["stomach"], "main_segmental_bronchi_modules.json")

    def test_resolve_profile_paths(self):
        app_dir = r"D:\app"
        gastro = resolve_profile_paths(app_dir, PROFILE_GASTROSCOPY)
        self.assertEqual(
            gastro.settings_path,
            os.path.join(app_dir, "profiles", PROFILE_GASTROSCOPY, "settings.json"),
        )
        self.assertEqual(
            gastro.replacements_path,
            os.path.join(app_dir, "profiles", PROFILE_GASTROSCOPY, "replacements.json"),
        )

        colono = resolve_profile_paths(app_dir, PROFILE_COLONOSCOPY)
        self.assertEqual(
            colono.settings_path,
            os.path.join(app_dir, "profiles", PROFILE_COLONOSCOPY, "settings.json"),
        )
        self.assertEqual(
            colono.replacements_path,
            os.path.join(app_dir, "profiles", PROFILE_COLONOSCOPY, "replacements.json"),
        )

    def test_resolve_legacy_profile_paths(self):
        app_dir = r"D:\app"
        gastro = resolve_legacy_profile_paths(app_dir, PROFILE_GASTROSCOPY)
        self.assertEqual(gastro.settings_path, os.path.join(app_dir, "settings.json"))
        self.assertEqual(gastro.replacements_path, os.path.join(app_dir, "replacements.json"))

        colono = resolve_legacy_profile_paths(app_dir, PROFILE_COLONOSCOPY)
        self.assertEqual(colono.settings_path, os.path.join(app_dir, "settings_colonoscopy.json"))
        self.assertEqual(colono.replacements_path, os.path.join(app_dir, "replacements_colonoscopy.json"))

    def test_ensure_profile_storage_paths_migrates_legacy_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            legacy_settings = os.path.join(tmp, "settings_colonoscopy.json")
            legacy_replacements = os.path.join(tmp, "replacements_colonoscopy.json")
            with open(legacy_settings, "w", encoding="utf-8") as f:
                f.write('{"sheet_name":"Лист1","last_study_no":"synthetic"}')
            with open(legacy_replacements, "w", encoding="utf-8") as f:
                f.write('{"device":{"A":"1"}}')

            paths = ensure_profile_storage_paths(tmp, PROFILE_COLONOSCOPY)
            self.assertTrue(os.path.exists(paths.settings_path))
            self.assertTrue(os.path.exists(paths.replacements_path))

            with open(paths.settings_path, "r", encoding="utf-8") as f:
                settings = f.read()
                self.assertIn("Лист1", settings)
                self.assertNotIn("last_study_no", settings)
            with open(paths.replacements_path, "r", encoding="utf-8") as f:
                self.assertIn('"A"', f.read())


if __name__ == "__main__":
    unittest.main()

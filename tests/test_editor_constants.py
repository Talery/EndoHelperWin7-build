import unittest

from endohelper.ui.editors.constants import (
    defaults_section_options,
    module_file_options,
    section_for_module_file,
    section_for_template_file,
    template_file_options,
    template_files_for_sections,
)


class TestEditorConstants(unittest.TestCase):
    def test_template_file_options_use_titles_visibility_and_mapping(self):
        options = template_file_options(
            section_titles={
                "esophagus": "Rectum",
                "stomach": "Colon",
            },
            visible_sections=("esophagus", "stomach"),
            section_template_files={
                "esophagus": "rectum.txt",
                "stomach": "colon.txt",
            },
        )
        self.assertEqual(
            options,
            [
                ("Rectum (rectum.txt)", "rectum.txt"),
                ("Colon (colon.txt)", "colon.txt"),
            ],
        )

    def test_module_and_defaults_options_for_bronchoscopy(self):
        module_mapping = {
            "esophagus": "trachea_modules.json",
            "stomach": "main_segmental_bronchi_modules.json",
        }
        mod_options = module_file_options(
            section_titles={
                "esophagus": "Trachea",
                "stomach": "Main and segmental bronchi",
            },
            visible_sections=("esophagus", "stomach"),
            section_module_files=module_mapping,
        )
        self.assertEqual(
            mod_options,
            [
                ("Trachea (trachea_modules.json)", "trachea_modules.json"),
                (
                    "Main and segmental bronchi (main_segmental_bronchi_modules.json)",
                    "main_segmental_bronchi_modules.json",
                ),
            ],
        )

        defaults_options = defaults_section_options(
            section_titles={
                "esophagus": "Trachea",
                "stomach": "Main and segmental bronchi",
            },
            visible_sections=("esophagus", "stomach"),
        )
        self.assertEqual(
            defaults_options,
            [
                ("Trachea", "esophagus"),
                ("Main and segmental bronchi", "stomach"),
            ],
        )

    def test_template_files_and_reverse_mapping(self):
        mapping = {
            "esophagus": "trachea.txt",
            "stomach": "main_segmental_bronchi.txt",
        }
        self.assertEqual(
            template_files_for_sections(("esophagus", "stomach"), section_template_files=mapping),
            ["trachea.txt", "main_segmental_bronchi.txt"],
        )
        self.assertEqual(
            section_for_template_file(
                "main_segmental_bronchi.txt",
                section_template_files=mapping,
            ),
            "stomach",
        )
        self.assertEqual(
            section_for_module_file(
                "main_segmental_bronchi_modules.json",
                section_module_files={
                    "esophagus": "trachea_modules.json",
                    "stomach": "main_segmental_bronchi_modules.json",
                },
            ),
            "stomach",
        )


if __name__ == "__main__":
    unittest.main()

import unittest

from endohelper.ui.app_menu_section_helpers import (
    get_section_titles_for_menu,
    get_visible_sections_for_menu,
    section_label_for_menu,
)


class TestAppMenuSectionHelpers(unittest.TestCase):
    def test_get_section_titles_for_menu_returns_copy_or_empty(self):
        self.assertEqual(get_section_titles_for_menu(lambda: {"stomach": "Желудок"}), {"stomach": "Желудок"})
        self.assertEqual(get_section_titles_for_menu(lambda: "bad"), {})
        self.assertEqual(get_section_titles_for_menu(lambda: 123), {})

    def test_get_visible_sections_filters_and_deduplicates(self):
        allowed = ("esophagus", "stomach", "duodenum")
        getter = lambda: ("stomach", "stomach", "invalid", "duodenum")
        self.assertEqual(get_visible_sections_for_menu(getter, allowed), ("stomach", "duodenum"))
        self.assertEqual(get_visible_sections_for_menu(lambda: (), allowed), allowed)

    def test_section_label_prefers_titles_and_falls_back_to_defaults(self):
        self.assertEqual(
            section_label_for_menu(
                section="stomach",
                section_titles={"stomach": "Желудок (кастом)"},
                default_titles={"stomach": "Желудок"},
            ),
            "Желудок (кастом)",
        )
        self.assertEqual(
            section_label_for_menu(
                section="stomach",
                section_titles={},
                default_titles={"stomach": "Желудок"},
            ),
            "Желудок",
        )


if __name__ == "__main__":
    unittest.main()

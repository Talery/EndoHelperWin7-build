import unittest

from endohelper.ui.editors.vars_scanner import extract_vars_from_text, scan_vars_from_templates


class TestVarsScanner(unittest.TestCase):
    def test_extract_vars_from_text_supports_square_and_curly(self):
        text = "A [MUCOSA] B {LUMEN}"
        self.assertEqual(extract_vars_from_text(text), {"MUCOSA", "LUMEN"})

    def test_scan_vars_from_templates_with_profile_mapping(self):
        mapping = {
            "esophagus": "rectum.txt",
            "stomach": "colon.txt",
            "duodenum": "terminal_section.txt",
        }
        texts = {
            "rectum.txt": "[RECTUM_VAR]",
            "colon.txt": "[COLON_VAR]",
            "terminal_section.txt": "[TERMINAL_VAR]",
        }

        result = scan_vars_from_templates(texts, section_template_files=mapping)

        self.assertEqual(result["esophagus"], ["RECTUM_VAR"])
        self.assertEqual(result["stomach"], ["COLON_VAR"])
        self.assertEqual(result["duodenum"], ["TERMINAL_VAR"])


if __name__ == "__main__":
    unittest.main()

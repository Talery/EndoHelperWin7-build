import os
import tempfile
import unittest

from endohelper.core.protocol_texts import (
    load_variants,
    load_all_variants,
    load_conclusion_aliases,
    build_conclusion_from_selections,
    DEFAULT_CONCLUSION_IF_ALL_NORMAL,
    NORMAL_WORD,
)


class TestProtocolTexts(unittest.TestCase):
    def test_load_variants(self):
        content = (
            "Normal - {\n"
            "Line1 [X]\n"
            "}\n"
            "\n"
            "Variant - {\n"
            "Line2\n"
            "}\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "esophagus.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)

            variants = load_variants(path)
            self.assertEqual(variants.get("Normal"), "Line1 [X]")
            self.assertEqual(variants.get("Variant"), "Line2")

    def test_build_conclusion_all_normal(self):
        result = build_conclusion_from_selections(
            NORMAL_WORD,
            NORMAL_WORD,
            NORMAL_WORD,
            selected_modules_by_section={"esophagus": [], "stomach": [], "duodenum": []},
            modules_by_section=({}, {}, {}),
        )
        self.assertEqual(result, DEFAULT_CONCLUSION_IF_ALL_NORMAL)

    def test_build_conclusion_with_modules(self):
        selected = {"esophagus": ["M1"], "stomach": [], "duodenum": []}
        modules_by_section = (
            {"M1": type("MD", (), {"conclusion": "Mod"})()},
            {},
            {},
        )
        result = build_conclusion_from_selections(
            es_choice="Base",
            st_choice=NORMAL_WORD,
            du_choice=NORMAL_WORD,
            selected_modules_by_section=selected,
            modules_by_section=modules_by_section,
        )
        self.assertEqual(result, "Base. Mod.")

    def test_load_all_variants_uses_profile_template_filenames(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = {
                "rectum.txt": "Normal - {\nRectum\n}\n",
                "colon.txt": "Normal - {\nColon\n}\n",
                "terminal_section.txt": "Normal - {\nTerminal\n}\n",
            }
            for filename, content in files.items():
                with open(os.path.join(tmp, filename), "w", encoding="utf-8") as f:
                    f.write(content)

            es, st, du = load_all_variants(
                tmp,
                section_template_files={
                    "esophagus": "rectum.txt",
                    "stomach": "colon.txt",
                    "duodenum": "terminal_section.txt",
                },
            )
            self.assertEqual(es.get("Normal"), "Rectum")
            self.assertEqual(st.get("Normal"), "Colon")
            self.assertEqual(du.get("Normal"), "Terminal")

    def test_load_all_variants_falls_back_to_legacy_template_filenames(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = {
                "esophagus.txt": "Normal - {\nLegacy E\n}\n",
                "stomach.txt": "Normal - {\nLegacy S\n}\n",
                "duodenum.txt": "Normal - {\nLegacy D\n}\n",
            }
            for filename, content in files.items():
                with open(os.path.join(tmp, filename), "w", encoding="utf-8") as f:
                    f.write(content)

            es, st, du = load_all_variants(
                tmp,
                section_template_files={
                    "esophagus": "rectum.txt",
                    "stomach": "colon.txt",
                    "duodenum": "terminal_section.txt",
                },
            )
            self.assertEqual(es.get("Normal"), "Legacy E")
            self.assertEqual(st.get("Normal"), "Legacy S")
            self.assertEqual(du.get("Normal"), "Legacy D")



    def test_load_conclusion_aliases_normalizes_and_filters(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "conclusion_aliases.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write(
                    "{\n"
                    '  "stomach": {" Оперированный желудок ": " ", "Полип": "Полип желудка"},\n'
                    '  "duodenum": {" ": "x"},\n'
                    '  "other": {"X": "Y"}\n'
                    "}\n"
                )

            aliases = load_conclusion_aliases(tmp)

            self.assertEqual(
                aliases,
                {
                    "stomach": {
                        "Полип": "Полип желудка",
                    }
                },
            )
if __name__ == "__main__":
    unittest.main()


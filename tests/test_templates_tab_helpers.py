import unittest

from endohelper.ui.editors.templates_tab_helpers import (
    drop_base_default_variant,
    fallback_default_key,
    is_variant_default_base,
    is_variant_included_in_conclusion,
    normalize_base_defaults,
    normalize_conclusion_aliases,
    rename_base_default_variant,
    rename_conclusion_variant,
    resolve_existing_template_path,
    resolve_file_options,
    selected_option_filename,
    selected_option_label,
    selected_section,
    set_variant_default_base,
    set_variant_included_in_conclusion,
)


class TestTemplatesTabHelpers(unittest.TestCase):
    def test_options_and_selected_values(self):
        options = resolve_file_options([("Пищевод", "esophagus.txt")], fallback_files=("x.txt",))
        self.assertEqual(options, [("Пищевод", "esophagus.txt")])
        self.assertEqual(selected_option_filename("Пищевод", options, "fallback.txt"), "esophagus.txt")
        self.assertEqual(selected_option_filename("custom.txt", options, "fallback.txt"), "custom.txt")
        self.assertEqual(selected_option_label("esophagus.txt", options), "Пищевод")

    def test_selected_section_prefers_mapping_then_default_names(self):
        self.assertEqual(selected_section("gastric.txt", {"stomach": "gastric.txt"}), "stomach")
        self.assertEqual(selected_section("duodenum.txt", {}), "duodenum")
        self.assertEqual(selected_section("unknown.txt", {}), "")

    def test_base_defaults_helpers(self):
        normalized = normalize_base_defaults({"__base_default__": {"stomach": "Норма", "duodenum": ""}})
        self.assertEqual(normalized, {"stomach": "Норма"})

        self.assertEqual(fallback_default_key(["A", "Норма", "B"]), "Норма")
        self.assertEqual(fallback_default_key(["A", "B"]), "A")

        defaults = set_variant_default_base({}, "stomach", "S1", True)
        self.assertTrue(is_variant_default_base(defaults, "stomach", "S1"))

        renamed = rename_base_default_variant(defaults, "stomach", "S1", "S2")
        self.assertEqual(renamed.get("stomach"), "S2")

        dropped = drop_base_default_variant(renamed, "stomach", "S2", "Норма")
        self.assertEqual(dropped.get("stomach"), "Норма")

    def test_conclusion_aliases_helpers(self):
        normalized = normalize_conclusion_aliases(
            {"stomach": {"A": "Алиас A", "B": ""}, "duodenum": "bad", "esophagus": {"": "skip"}}
        )
        self.assertEqual(normalized.get("stomach"), {"A": "Алиас A"})
        self.assertNotIn("duodenum", normalized)

        aliases = set_variant_included_in_conclusion({}, "stomach", "A", True)
        self.assertTrue(is_variant_included_in_conclusion(aliases, "stomach", "A"))

        renamed = rename_conclusion_variant(aliases, "stomach", "A", "A2")
        self.assertIn("A2", renamed.get("stomach", {}))
        self.assertNotIn("A", renamed.get("stomach", {}))

        removed = set_variant_included_in_conclusion(renamed, "stomach", "A2", False)
        self.assertFalse(is_variant_included_in_conclusion(removed, "stomach", "A2"))

    def test_resolve_existing_template_path_uses_legacy_when_needed(self):
        section_template_files = {"stomach": "stomach_v2.txt"}
        path_resolver = lambda name: f"C:/repo/{name}"
        existing = {"C:/repo/stomach.txt"}
        path_exists = lambda path: path in existing

        path, source_name = resolve_existing_template_path(
            filename="stomach_v2.txt",
            path_resolver=path_resolver,
            section_template_files=section_template_files,
            path_exists=path_exists,
        )

        self.assertEqual(path, "C:/repo/stomach.txt")
        self.assertEqual(source_name, "stomach.txt")


if __name__ == "__main__":
    unittest.main()

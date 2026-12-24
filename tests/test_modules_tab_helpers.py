import unittest

from endohelper.ui.editors.modules_tab_helpers import (
    build_patch_label,
    default_patch_field,
    ensure_patch_list,
    normalize_modules_data,
    normalize_patch_op,
    rebuild_modules_dict_by_order,
    resolve_existing_module_path,
    resolve_file_options,
    selected_option_filename,
    selected_option_label,
    selected_section,
)


class TestModulesTabHelpers(unittest.TestCase):
    def test_resolve_file_options_filters_invalid_and_uses_valid(self):
        raw = [
            ("Пищевод", "eso.json"),
            ("", "bad.json"),
            ("broken", ""),
            ("short",),
            None,
        ]

        result = resolve_file_options(raw, fallback_files=("fallback.json",))

        self.assertEqual(result, [("Пищевод", "eso.json")])

    def test_resolve_file_options_falls_back_to_defaults(self):
        result = resolve_file_options([], fallback_files=("a.json", "b.json"))
        self.assertEqual(result, [("a.json", "a.json"), ("b.json", "b.json")])

    def test_selected_option_filename_and_label(self):
        options = [("Пищевод", "esophagus_modules.json")]

        self.assertEqual(
            selected_option_filename("Пищевод", options, "fallback.json"),
            "esophagus_modules.json",
        )
        self.assertEqual(
            selected_option_filename("custom_modules.json", options, "fallback.json"),
            "custom_modules.json",
        )
        self.assertEqual(selected_option_label("esophagus_modules.json", options), "Пищевод")

    def test_selected_section_uses_mapping_then_suffix_fallback(self):
        self.assertEqual(
            selected_section("gastric_modules.json", {"stomach": "gastric_modules.json"}),
            "stomach",
        )
        self.assertEqual(selected_section("custom_modules.json", {}), "custom")

    def test_resolve_existing_module_path_prefers_legacy_when_requested_missing(self):
        section_module_files = {"stomach": "stomach_modules_v2.json"}
        path_resolver = lambda name: f"C:/repo/{name}"
        existing = {"C:/repo/stomach_modules.json"}
        path_exists = lambda path: path in existing

        path, source_name = resolve_existing_module_path(
            filename="stomach_modules_v2.json",
            path_resolver=path_resolver,
            section_module_files=section_module_files,
            path_exists=path_exists,
        )

        self.assertEqual(path, "C:/repo/stomach_modules.json")
        self.assertEqual(source_name, "stomach_modules.json")

    def test_normalize_modules_data_and_rebuild_order(self):
        payload = normalize_modules_data({"modules": {"B": {"x": 1}, "A": {"x": 2}, "C": "bad"}})
        order, ordered = rebuild_modules_dict_by_order(payload, ["A", "B", "A"])

        self.assertEqual(order, ["A", "B"])
        self.assertEqual(list(ordered.keys()), ["A", "B"])
        self.assertEqual(payload["modules"], ordered)

    def test_patch_op_and_label_normalization(self):
        self.assertEqual(normalize_patch_op("insert"), "insert_text")
        self.assertEqual(normalize_patch_op("unknown"), "append_field")

        label = build_patch_label({"op": "set_field", "field": "MUCOSA", "value": "x " * 30})
        self.assertTrue(label.startswith("set: MUCOSA - "))
        self.assertIn("...", label)

    def test_default_patch_field_and_ensure_patch_list(self):
        self.assertEqual(default_patch_field(["A", "B"], fallback="X"), "A")
        self.assertEqual(default_patch_field([], fallback="X"), "X")

        patches = ensure_patch_list([], ["MUCOSA"], fallback_field="ALT")
        self.assertEqual(len(patches), 1)
        self.assertEqual(patches[0]["op"], "append_field")
        self.assertEqual(patches[0]["field"], "MUCOSA")
        self.assertEqual(patches[0]["value"], "")


if __name__ == "__main__":
    unittest.main()

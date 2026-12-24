import json
import os
import tempfile
import unittest

from endohelper.core.protocol_modules import (
    ModuleDef,
    apply_modules_to_template,
    build_conclusion_from_modules,
    load_all_modules,
    module_insert_text,
    module_is_insert,
)


class TestProtocolModules(unittest.TestCase):
    def test_apply_modules_to_template_set_and_append(self):
        template = "A [X], B [Y]."
        base_fields = {"X": "one", "Y": "two"}
        module_defs = {
            "M1": ModuleDef(
                name="M1",
                conclusion="",
                patches=[{"op": "append_field", "field": "X", "value": "add"}],
            ),
            "M2": ModuleDef(
                name="M2",
                conclusion="",
                patches=[{"op": "set_field", "field": "Y", "value": "set"}],
            ),
        }

        result = apply_modules_to_template(
            template=template,
            base_fields=base_fields,
            selected_modules=["M1", "M2"],
            module_defs=module_defs,
        )
        self.assertEqual(result, "A one, add, B set.")

    def test_apply_modules_to_template_no_duplicate_append(self):
        template = "X: [X]."
        base_fields = {"X": "one, add"}
        module_defs = {
            "M1": ModuleDef(
                name="M1",
                conclusion="",
                patches=[{"op": "append_field", "field": "X", "value": "add"}],
            ),
        }
        result = apply_modules_to_template(
            template=template,
            base_fields=base_fields,
            selected_modules=["M1"],
            module_defs=module_defs,
        )
        self.assertEqual(result, "X: one, add.")

    def test_build_conclusion_from_modules_dedup_and_order(self):
        defs = {
            "esophagus": {
                "M1": ModuleDef(name="M1", conclusion="Alpha", patches=[]),
            },
            "stomach": {
                "M2": ModuleDef(name="M2", conclusion="Beta", patches=[]),
                "M3": ModuleDef(name="M3", conclusion="Alpha", patches=[]),
            },
            "duodenum": {},
        }
        selected = {"esophagus": ["M1"], "stomach": ["M2", "M3"], "duodenum": []}
        result = build_conclusion_from_modules(selected, defs)
        # "Alpha" appears once, order follows sections.
        self.assertEqual(result, ["Alpha", "Beta"])

    def test_build_conclusion_from_modules_skips_module_with_empty_conclusion(self):
        defs = {
            "esophagus": {
                "эпит": ModuleDef(name="эпит", conclusion="", patches=[{"op": "insert_text", "value": "эпит"}]),
            },
            "stomach": {},
            "duodenum": {},
        }
        selected = {"esophagus": ["эпит"], "stomach": [], "duodenum": []}
        result = build_conclusion_from_modules(selected, defs)
        self.assertEqual(result, [])

    def test_load_all_modules_uses_profile_module_filenames(self):
        payload = {
            "modules": {
                "M": {
                    "conclusion": "C",
                    "patches": [{"op": "set_field", "field": "X", "value": "Y"}],
                }
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            files = {
                "rectum_modules.json": payload,
                "colon_modules.json": payload,
                "terminal_section_modules.json": payload,
            }
            for filename, data in files.items():
                with open(os.path.join(tmp, filename), "w", encoding="utf-8") as fh:
                    json.dump(data, fh, ensure_ascii=False, indent=2)

            es, st, du = load_all_modules(
                tmp,
                section_module_files={
                    "esophagus": "rectum_modules.json",
                    "stomach": "colon_modules.json",
                    "duodenum": "terminal_section_modules.json",
                },
            )
            self.assertIn("M", es)
            self.assertIn("M", st)
            self.assertIn("M", du)

    def test_load_all_modules_falls_back_to_legacy_filenames(self):
        payload = {"modules": {"Legacy": {"conclusion": "ok", "patches": []}}}
        with tempfile.TemporaryDirectory() as tmp:
            for filename in ("esophagus_modules.json", "stomach_modules.json", "duodenum_modules.json"):
                with open(os.path.join(tmp, filename), "w", encoding="utf-8") as fh:
                    json.dump(payload, fh, ensure_ascii=False, indent=2)

            es, st, du = load_all_modules(
                tmp,
                section_module_files={
                    "esophagus": "rectum_modules.json",
                    "stomach": "colon_modules.json",
                    "duodenum": "terminal_section_modules.json",
                },
            )
            self.assertIn("Legacy", es)
            self.assertIn("Legacy", st)
            self.assertIn("Legacy", du)

    def test_module_is_insert_detects_insert_patch(self):
        mod_insert = ModuleDef(
            name="Insert",
            conclusion="",
            patches=[{"op": "insert_text", "value": "Alpha"}],
        )
        mod_regular = ModuleDef(
            name="Regular",
            conclusion="",
            patches=[{"op": "append_field", "field": "X", "value": "Y"}],
        )
        self.assertTrue(module_is_insert(mod_insert))
        self.assertFalse(module_is_insert(mod_regular))
        mod_legacy_insert = ModuleDef(
            name="LegacyInsert",
            conclusion="",
            patches=[{"op": "insert", "value": "Alpha"}],
        )
        self.assertTrue(module_is_insert(mod_legacy_insert))

    def test_module_insert_text_uses_insert_patches_and_params(self):
        mod = ModuleDef(
            name="Insert",
            conclusion="",
            patches=[
                {"op": "insert_text", "value": "Alpha [cm]"},
                {"op": "insert_text", "value": "Beta"},
                {"op": "append_field", "field": "X", "value": "ignored"},
            ],
        )
        self.assertEqual(module_insert_text(mod, {"cm": "4"}), "Alpha 4\nBeta")

    def test_module_insert_text_supports_legacy_insert_alias(self):
        mod = ModuleDef(
            name="Insert",
            conclusion="",
            patches=[{"op": "insert", "value": "Legacy"}],
        )
        self.assertEqual(module_insert_text(mod, {}), "Legacy")

    def test_module_insert_text_applies_params_case_insensitive(self):
        mod = ModuleDef(
            name="Insert",
            conclusion="",
            patches=[{"op": "insert_text", "value": "Type [TXT], size [CM1]"}],
        )
        self.assertEqual(module_insert_text(mod, {"txt": "0-Is", "cm1": "12"}), "Type 0-Is, size 12")

    def test_build_conclusion_from_modules_appends_txt_params_when_not_in_template(self):
        defs = {
            "esophagus": {},
            "stomach": {
                "InsertMod": ModuleDef(name="InsertMod", conclusion="Эпителиальное образование", patches=[]),
            },
            "duodenum": {},
        }
        selected = {"esophagus": [], "stomach": ["InsertMod"], "duodenum": []}
        params = {"stomach": {"InsertMod": {"txt": "0-Is"}}}
        result = build_conclusion_from_modules(selected, defs, params)
        self.assertEqual(result, ["Эпителиальное образование 0-Is"])


if __name__ == "__main__":
    unittest.main()

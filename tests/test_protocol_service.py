import unittest
from unittest import mock

from endohelper.core.protocol_modules import ModuleDef
from endohelper.core.protocol_texts import DEFAULT_CONCLUSION_IF_ALL_NORMAL, NORMAL_WORD
from endohelper.core.services.profile_service import PROFILE_BRONCHOSCOPY, PROFILE_COLONOSCOPY, PROFILE_GASTROSCOPY
from endohelper.core.services.protocol_service import (
    ModuleRowState,
    build_module_rows,
    ProtocolAssets,
    build_auto_conclusion,
    build_protocol_conclusion_text,
    build_section_cache_key,
    build_section_text,
    extract_selected_module_names,
    ensure_protocol_assets,
    has_cm_placeholder,
    load_protocol_assets,
    load_template_variants,
    module_label,
    module_needs_cm,
    module_params_cache_key,
    pick_default_choice,
    pick_default_choice_for_section,
    pick_default_choices,
    resolve_section_text,
    update_module_params,
)


class TestProtocolService(unittest.TestCase):
    def test_pick_default_choice_prefers_norma(self):
        variants = {"Норма": "normal text", "Эрозия": "erosion text"}
        self.assertEqual(pick_default_choice(variants), "Норма")

    def test_pick_default_choice_fallback_to_first(self):
        variants = {"Вариант A": "A text", "Вариант B": "B text"}
        self.assertEqual(pick_default_choice(variants), "Вариант A")

    def test_pick_default_choice_prefers_norma_with_non_breaking_space(self):
        variants = {"Оперированный желудок": "op", "Норма\u00a0": "normal text"}
        self.assertEqual(pick_default_choice(variants), "Норма\u00a0")

    def test_pick_default_choices_for_assets(self):
        assets = ProtocolAssets(
            esophagus_variants={"Норма": "E"},
            stomach_variants={"S1": "S"},
            duodenum_variants={"D1": "D"},
            esophagus_modules={},
            stomach_modules={},
            duodenum_modules={},
            defaults_by_section={},
        )
        self.assertEqual(pick_default_choices(assets), ("Норма", "S1", "D1"))

    def test_pick_default_choices_honors_base_defaults_metadata(self):
        assets = ProtocolAssets(
            esophagus_variants={"Норма": "E", "E2": "E"},
            stomach_variants={"Норма": "S", "S2": "S"},
            duodenum_variants={"D1": "D"},
            esophagus_modules={},
            stomach_modules={},
            duodenum_modules={},
            defaults_by_section={"__base_default__": {"stomach": "S2"}},
        )
        self.assertEqual(pick_default_choices(assets), ("Норма", "S2", "D1"))

    def test_pick_default_choice_for_section_matches_base_default_loosely(self):
        variants = {"Норма": "normal", "Оперированный желудок": "operated"}
        defaults = {"__base_default__": {" Stomach ": "  нОрМа  "}}
        self.assertEqual(pick_default_choice_for_section("stomach", variants, defaults), "Норма")

    def test_load_protocol_assets_wraps_raw_payload(self):
        raw = (
            ({"Норма": "E"}, {"S1": "S"}, {"D1": "D"}),
            (
                {"M1": ModuleDef(name="M1", conclusion="C1", patches=[])},
                {},
                {},
            ),
            {"esophagus": {"A": "1"}},
        )
        section_template_files = {"esophagus": "rectum.txt"}
        with mock.patch("endohelper.core.services.protocol_service.load_all_variants_and_modules", return_value=raw) as load_mock:
            assets = load_protocol_assets(
                r"D:\protocol_texts",
                section_template_files=section_template_files,
            )

        self.assertIsInstance(assets, ProtocolAssets)
        self.assertIn("Норма", assets.esophagus_variants)
        self.assertIn("M1", assets.esophagus_modules)
        self.assertIn("esophagus", assets.defaults_by_section)
        load_mock.assert_called_once_with(
            r"D:\protocol_texts",
            section_template_files=section_template_files,
            section_module_files=None,
        )

    def test_load_protocol_assets_passes_section_module_mapping(self):
        raw = (({}, {}, {}), ({}, {}, {}), {})
        module_files = {"esophagus": "rectum_modules.json"}
        with mock.patch("endohelper.core.services.protocol_service.load_all_variants_and_modules", return_value=raw) as load_mock:
            load_protocol_assets(
                r"D:\protocol_texts",
                section_module_files=module_files,
            )

        load_mock.assert_called_once_with(
            r"D:\protocol_texts",
            section_template_files=None,
            section_module_files=module_files,
        )

    def test_ensure_protocol_assets_handles_legacy_tuple(self):
        raw = (
            ({"Норма": "E"}, {"S1": "S"}, {"D1": "D"}),
            ({}, {}, {}),
            {"esophagus": {"A": "1"}},
        )
        assets = ensure_protocol_assets(raw)
        self.assertIsInstance(assets, ProtocolAssets)
        self.assertIn("Норма", assets.esophagus_variants)

    def test_module_params_cache_key_is_stable(self):
        params = {
            "B": {"cm": 12},
            "a": {"cm": "10", "x": "1"},
        }
        key = module_params_cache_key(params)
        self.assertEqual(
            key,
            (
                ("a", (("cm", "10"), ("x", "1"))),
                ("B", (("cm", "12"),)),
            ),
        )

    def test_build_section_cache_key(self):
        key = build_section_cache_key(
            section="esophagus",
            choice="Норма",
            selected_modules=["M2", "M1"],
            base_text="BASE",
            defaults_for_section={"B": "2", "A": "1"},
            module_params_for_section={"M1": {"cm": 3}},
        )
        self.assertEqual(key[0], "esophagus")
        self.assertEqual(key[1], "Норма")
        self.assertEqual(key[2], ("M2", "M1"))
        self.assertEqual(key[3], "BASE")
        self.assertEqual(key[4], (("A", "1"), ("B", "2")))
        self.assertEqual(key[5], (("M1", (("cm", "3"),)),))

    def test_has_cm_placeholder(self):
        self.assertTrue(has_cm_placeholder("полип [cm] см"))
        self.assertTrue(has_cm_placeholder("полип {cm} см"))
        self.assertTrue(has_cm_placeholder("полип [cm2] см"))
        self.assertTrue(has_cm_placeholder("полип {cm10} см"))
        self.assertTrue(has_cm_placeholder("полип [txt] тип"))
        self.assertTrue(has_cm_placeholder("полип {txt2} тип"))
        self.assertFalse(has_cm_placeholder("без параметра"))

    def test_module_needs_cm(self):
        mod1 = ModuleDef(name="Полип [cm] см", conclusion="", patches=[])
        mod2 = ModuleDef(name="Полип", conclusion="До {cm} мм", patches=[])
        mod3 = ModuleDef(name="Полип", conclusion="", patches=[{"value": "x [cm]"}])
        mod4 = ModuleDef(name="Полип", conclusion="", patches=[{"value": "x"}])
        mod5 = ModuleDef(name="Полип [cm1]/[cm2] см", conclusion="", patches=[])
        mod6 = ModuleDef(name="Полип [txt]", conclusion="", patches=[])
        self.assertTrue(module_needs_cm(mod1))
        self.assertTrue(module_needs_cm(mod2))
        self.assertTrue(module_needs_cm(mod3))
        self.assertTrue(module_needs_cm(mod5))
        self.assertTrue(module_needs_cm(mod6))
        self.assertFalse(module_needs_cm(mod4))
        self.assertFalse(module_needs_cm(None))

    def test_module_label(self):
        self.assertEqual(module_label("Полип [cm] см"), "Полип см")
        self.assertEqual(module_label("Полип {cm}  см"), "Полип см")
        self.assertEqual(module_label("Полип [cm1] и {cm2} мм"), "Полип и мм")

    def test_update_module_params(self):
        params = {"esophagus": {"A": {"cm": "1"}}}
        updated = update_module_params(params, "esophagus", "B", "12")
        self.assertEqual(updated["esophagus"]["A"]["cm"], "1")
        self.assertEqual(updated["esophagus"]["B"]["cm"], "12")

        updated = update_module_params(updated, "esophagus", "B", "cm2", "7")
        self.assertEqual(updated["esophagus"]["B"]["cm2"], "7")

        cleared = update_module_params(updated, "esophagus", "A", "")
        self.assertNotIn("A", cleared["esophagus"])
        self.assertIn("B", cleared["esophagus"])

        cleared = update_module_params(cleared, "esophagus", "B", "cm2", "")
        self.assertNotIn("cm2", cleared["esophagus"]["B"])

    def test_build_module_rows(self):
        defs = {
            "B модуль": ModuleDef(name="B модуль", conclusion="", patches=[]),
            "A модуль [cm]": ModuleDef(name="A модуль [cm]", conclusion="", patches=[]),
        }
        rows = build_module_rows(
            module_defs=defs,
            preselected_modules=["A модуль [cm]"],
            module_params_for_section={"A модуль [cm]": {"cm": "11"}},
        )

        self.assertEqual(len(rows), 2)
        self.assertTrue(all(isinstance(r, ModuleRowState) for r in rows))
        self.assertEqual(rows[0].name, "B модуль")
        self.assertFalse(rows[0].selected)
        self.assertFalse(rows[0].needs_cm)
        self.assertEqual(rows[0].cm_value, "")

        self.assertEqual(rows[1].name, "A модуль [cm]")
        self.assertEqual(rows[1].label, "A модуль")
        self.assertTrue(rows[1].selected)
        self.assertTrue(rows[1].needs_cm)
        self.assertEqual(rows[1].cm_value, "11")

    def test_build_module_rows_with_multiple_cm_params(self):
        defs = {
            "A модуль [cm1]/[cm2]": ModuleDef(
                name="A модуль [cm1]/[cm2]",
                conclusion="",
                patches=[],
            ),
        }
        rows = build_module_rows(
            module_defs=defs,
            preselected_modules=["A модуль [cm1]/[cm2]"],
            module_params_for_section={"A модуль [cm1]/[cm2]": {"cm1": "4", "cm2": "9"}},
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].param_keys, ("cm1", "cm2"))
        self.assertEqual(rows[0].param_values, (("cm1", "4"), ("cm2", "9")))

    def test_build_module_rows_marks_insert_modules(self):
        defs = {
            "Insert mod": ModuleDef(
                name="Insert mod",
                conclusion="",
                patches=[{"op": "insert_text", "value": "Alpha"}],
            ),
        }
        rows = build_module_rows(
            module_defs=defs,
            preselected_modules=[],
            module_params_for_section={},
        )
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0].is_insert)

    def test_extract_selected_module_names(self):
        flags = {"A": True, "B": False, "C": 1, "D": 0}
        self.assertEqual(extract_selected_module_names(flags), ["A", "C"])

    def test_resolve_section_text_uses_cache(self):
        modules = ({}, {}, {})
        defaults = {"esophagus": {}}
        params = {"esophagus": {}}
        variants = {"Норма": "BASE"}
        selected = ["M1"]
        cache = {}

        with mock.patch("endohelper.core.services.protocol_service.apply_modules_for_section", return_value="OUT") as apply_mock:
            t1, cache = resolve_section_text(
                cache=cache,
                section="esophagus",
                choice="Норма",
                variants=variants,
                selected_modules=selected,
                defaults_by_section=defaults,
                module_params_by_section=params,
                modules_by_section=modules,
            )
            t2, cache2 = resolve_section_text(
                cache=cache,
                section="esophagus",
                choice="Норма",
                variants=variants,
                selected_modules=selected,
                defaults_by_section=defaults,
                module_params_by_section=params,
                modules_by_section=modules,
            )

        self.assertEqual(t1, "OUT")
        self.assertEqual(t2, "OUT")
        self.assertEqual(cache, cache2)
        self.assertIs(cache, cache2)
        apply_mock.assert_called_once()

    def test_build_section_text_delegates(self):
        modules = ({}, {}, {})
        defaults = {"esophagus": {}}
        params = {"esophagus": {}}
        with mock.patch("endohelper.core.services.protocol_service.apply_modules_for_section", return_value="OUT") as apply_mock:
            result = build_section_text(
                section="esophagus",
                base_text="BASE",
                selected_modules=["M1"],
                modules_by_section=modules,
                defaults_by_section=defaults,
                module_params_by_section=params,
            )

        self.assertEqual(result, "OUT")
        apply_mock.assert_called_once()

    def test_build_auto_conclusion_delegates(self):
        with mock.patch("endohelper.core.services.protocol_service.build_conclusion_from_selections", return_value="OK.") as conc_mock:
            result = build_auto_conclusion(
                esophagus_choice="Норма",
                stomach_choice="Норма",
                duodenum_choice="Норма",
                selected_modules_by_section={"esophagus": [], "stomach": [], "duodenum": []},
                modules_by_section=({}, {}, {}),
                module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
            )

        self.assertEqual(result, "OK.")
        conc_mock.assert_called_once()

    def test_build_protocol_conclusion_text_colonoscopy_without_opt_in_returns_empty(self):
        with mock.patch("endohelper.core.services.protocol_service.build_auto_conclusion") as conc_mock:
            result = build_protocol_conclusion_text(
                active_profile_id=PROFILE_COLONOSCOPY,
                visible_sections=("esophagus", "stomach", "duodenum"),
                section_choices={"esophagus": "Любой", "stomach": "Другой", "duodenum": NORMAL_WORD},
                selected_modules_by_section={"esophagus": [], "stomach": [], "duodenum": []},
                modules_by_section=({}, {}, {}),
                module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
                conclusion_aliases_by_section={},
                conclusion_priority={},
            )

        self.assertEqual(result, "")
        conc_mock.assert_not_called()

    def test_build_protocol_conclusion_text_kupol_without_opt_in_returns_empty(self):
        with mock.patch("endohelper.core.services.protocol_service.build_auto_conclusion") as conc_mock:
            result = build_protocol_conclusion_text(
                active_profile_id=PROFILE_COLONOSCOPY,
                visible_sections=("esophagus", "stomach", "duodenum"),
                section_choices={"esophagus": NORMAL_WORD, "stomach": NORMAL_WORD, "duodenum": "Купол"},
                selected_modules_by_section={"esophagus": [], "stomach": [], "duodenum": []},
                modules_by_section=({}, {}, {}),
                module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
                conclusion_aliases_by_section={},
                conclusion_priority={},
            )

        self.assertEqual(result, "")
        conc_mock.assert_not_called()

    def test_build_protocol_conclusion_text_kupol_stays_excluded_even_with_modules(self):
        with mock.patch(
            "endohelper.core.services.protocol_service.build_auto_conclusion",
            return_value="Эпит.",
        ) as conc_mock:
            result = build_protocol_conclusion_text(
                active_profile_id=PROFILE_COLONOSCOPY,
                visible_sections=("esophagus", "stomach", "duodenum"),
                section_choices={"esophagus": NORMAL_WORD, "stomach": NORMAL_WORD, "duodenum": "Купол"},
                selected_modules_by_section={"esophagus": ["эпит"], "stomach": [], "duodenum": []},
                modules_by_section=({}, {}, {}),
                module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
                conclusion_aliases_by_section={},
                conclusion_priority={},
            )

        self.assertEqual(result, "Эпит.")
        conc_mock.assert_called_once_with(
            esophagus_choice=NORMAL_WORD,
            stomach_choice=NORMAL_WORD,
            duodenum_choice=NORMAL_WORD,
            selected_modules_by_section={"esophagus": ["эпит"], "stomach": [], "duodenum": []},
            modules_by_section=({}, {}, {}),
            module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
        )

    def test_build_protocol_conclusion_text_empty_colonoscopy_choice_does_not_count_as_normal(self):
        with mock.patch("endohelper.core.services.protocol_service.build_auto_conclusion") as conc_mock:
            result = build_protocol_conclusion_text(
                active_profile_id=PROFILE_COLONOSCOPY,
                visible_sections=("esophagus", "stomach", "duodenum"),
                section_choices={"esophagus": NORMAL_WORD, "stomach": "", "duodenum": NORMAL_WORD},
                selected_modules_by_section={"esophagus": [], "stomach": [], "duodenum": []},
                modules_by_section=({}, {}, {}),
                module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
                conclusion_aliases_by_section={},
                conclusion_priority={},
            )

        self.assertEqual(result, "")
        conc_mock.assert_not_called()

    def test_build_protocol_conclusion_text_bronchoscopy_without_opt_in_returns_empty(self):
        with mock.patch("endohelper.core.services.protocol_service.build_auto_conclusion") as conc_mock:
            result = build_protocol_conclusion_text(
                active_profile_id=PROFILE_BRONCHOSCOPY,
                visible_sections=("esophagus", "stomach"),
                section_choices={"esophagus": "Любой", "stomach": "Любой", "duodenum": "Игнор"},
                selected_modules_by_section={"esophagus": [], "stomach": [], "duodenum": []},
                modules_by_section=({}, {}, {}),
                module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
                conclusion_aliases_by_section={},
                conclusion_priority={},
            )

        self.assertEqual(result, "")
        conc_mock.assert_not_called()

    def test_build_protocol_conclusion_text_gastroscopy_without_opt_in_returns_empty(self):
        with mock.patch("endohelper.core.services.protocol_service.build_auto_conclusion") as conc_mock:
            result = build_protocol_conclusion_text(
                active_profile_id=PROFILE_GASTROSCOPY,
                visible_sections=("esophagus", "stomach", "duodenum"),
                section_choices={"esophagus": "Варикоз", "stomach": NORMAL_WORD, "duodenum": NORMAL_WORD},
                selected_modules_by_section={"esophagus": [], "stomach": [], "duodenum": []},
                modules_by_section=({}, {}, {}),
                module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
                conclusion_aliases_by_section={},
                conclusion_priority={},
            )

        self.assertEqual(result, "")
        conc_mock.assert_not_called()

    def test_build_protocol_conclusion_text_gastroscopy_uses_opted_in_alias(self):
        with mock.patch("endohelper.core.services.protocol_service.build_auto_conclusion", return_value="Варикоз вен пищевода.") as conc_mock:
            result = build_protocol_conclusion_text(
                active_profile_id=PROFILE_GASTROSCOPY,
                visible_sections=("esophagus", "stomach", "duodenum"),
                section_choices={"esophagus": "Варикоз", "stomach": NORMAL_WORD, "duodenum": NORMAL_WORD},
                selected_modules_by_section={"esophagus": [], "stomach": [], "duodenum": []},
                modules_by_section=({}, {}, {}),
                module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
                conclusion_aliases_by_section={"esophagus": {"Варикоз": "Варикоз вен пищевода"}},
                conclusion_priority={},
            )

        self.assertEqual(result, "Варикоз вен пищевода.")
        conc_mock.assert_called_once_with(
            esophagus_choice="Варикоз вен пищевода",
            stomach_choice=NORMAL_WORD,
            duodenum_choice=NORMAL_WORD,
            selected_modules_by_section={"esophagus": [], "stomach": [], "duodenum": []},
            modules_by_section=({}, {}, {}),
            module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
        )

    def test_build_protocol_conclusion_text_colonoscopy_all_explicitly_normal_returns_default(self):
        with mock.patch("endohelper.core.services.protocol_service.build_auto_conclusion") as conc_mock:
            result = build_protocol_conclusion_text(
                active_profile_id=PROFILE_COLONOSCOPY,
                visible_sections=("esophagus", "stomach", "duodenum"),
                section_choices={"esophagus": NORMAL_WORD, "stomach": NORMAL_WORD, "duodenum": NORMAL_WORD},
                selected_modules_by_section={"esophagus": [], "stomach": [], "duodenum": []},
                modules_by_section=({}, {}, {}),
                module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
                conclusion_aliases_by_section={},
                conclusion_priority={},
            )

        self.assertEqual(result, DEFAULT_CONCLUSION_IF_ALL_NORMAL)
        conc_mock.assert_not_called()

    def test_build_protocol_conclusion_text_colonoscopy_uses_opted_in_alias(self):
        with mock.patch("endohelper.core.services.protocol_service.build_auto_conclusion", return_value="Operated stomach.") as conc_mock:
            result = build_protocol_conclusion_text(
                active_profile_id=PROFILE_COLONOSCOPY,
                visible_sections=("esophagus", "stomach", "duodenum"),
                section_choices={"esophagus": NORMAL_WORD, "stomach": "Operated", "duodenum": NORMAL_WORD},
                selected_modules_by_section={"esophagus": [], "stomach": [], "duodenum": []},
                modules_by_section=({}, {}, {}),
                module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
                conclusion_aliases_by_section={"stomach": {"Operated": "Operated stomach"}},
                conclusion_priority={},
            )

        self.assertEqual(result, "Operated stomach.")
        conc_mock.assert_called_once_with(
            esophagus_choice=NORMAL_WORD,
            stomach_choice="Operated stomach",
            duodenum_choice=NORMAL_WORD,
            selected_modules_by_section={"esophagus": [], "stomach": [], "duodenum": []},
            modules_by_section=({}, {}, {}),
            module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
        )

    def test_build_protocol_conclusion_text_applies_priority(self):
        with mock.patch("endohelper.core.services.protocol_service.build_auto_conclusion", return_value="Атрофия. Гастрит."):
            result = build_protocol_conclusion_text(
                active_profile_id="gastroscopy",
                visible_sections=("esophagus", "stomach", "duodenum"),
                section_choices={"esophagus": "Varicose", "stomach": NORMAL_WORD, "duodenum": NORMAL_WORD},
                selected_modules_by_section={"esophagus": [], "stomach": [], "duodenum": []},
                modules_by_section=({}, {}, {}),
                module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
                conclusion_aliases_by_section={"esophagus": {"Varicose": "Varicose"}},
                conclusion_priority={"атрофия": 1, "гастрит": 0},
            )

        self.assertEqual(result, "Гастрит. Атрофия.")

    def test_load_template_variants_wraps_non_dict(self):
        with mock.patch("endohelper.core.services.protocol_service.load_variants", return_value=None) as load_mock:
            variants = load_template_variants(r"D:\protocol_texts\esophagus.txt")

        self.assertEqual(variants, {})
        load_mock.assert_called_once()


if __name__ == "__main__":
    unittest.main()

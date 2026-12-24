import unittest

from endohelper.ui.protocol_controller import ProtocolController


class _StubContext:
    def __init__(self):
        self.calls = []
        self.active_profile_id = "operation"
        self.selected_by_section = {"esophagus": ["M1", "M2"]}
        self.manual_override_by_section = {"esophagus": False, "stomach": False, "duodenum": False}
        self.section_texts = {
            "esophagus": "E",
            "stomach": "S",
            "duodenum": "D",
        }
        self.visible_sections = ("esophagus", "stomach")
        self.conclusion_text = "C"
        self._conclusion_manual = False
        self._conclusion_auto_findings = []
        self._conclusion_auto_suffix = ""

    def log_info(self, _msg: str) -> None:
        return None

    def log_err(self, _msg: str) -> None:
        return None

    def protocol_load_text_variants(self) -> None:
        self.calls.append(("load",))

    def protocol_reset_defaults(self) -> None:
        self.calls.append(("reset",))

    def protocol_reset_section_defaults(self, section: str) -> None:
        self.calls.append(("reset_section", section))

    def protocol_rebuild_section_text(self, section: str, update_conclusion: bool = True) -> None:
        self.calls.append(("rebuild", section, bool(update_conclusion)))

    def protocol_selected_modules_list(self, section: str):
        self.calls.append(("selected_list", section))
        return list(self.selected_by_section.get(section, []))

    def protocol_set_selected_modules(self, section: str, values) -> None:
        self.calls.append(("set_selected", section, tuple(values)))

    def protocol_save_settings_prefer_debounced(self) -> None:
        self.calls.append(("save_settings",))

    def protocol_sync_module_param_visibility(self, section: str) -> None:
        self.calls.append(("sync_params", section))

    def protocol_mark_section_manual_override(self, section: str) -> None:
        self.calls.append(("mark_section_manual", section))
        self.manual_override_by_section[section] = True

    def protocol_mark_conclusion_manual_override(self) -> None:
        self.calls.append(("mark_conclusion_manual",))
        self._conclusion_manual = True

    def protocol_clear_section_manual_override(self, section: str) -> None:
        self.calls.append(("clear_section_manual", section))
        self.manual_override_by_section[section] = False

    def protocol_is_section_manual_override(self, section: str) -> bool:
        self.calls.append(("is_section_manual", section))
        return bool(self.manual_override_by_section.get(section, False))

    def protocol_is_conclusion_manual_override(self) -> bool:
        self.calls.append(("is_conclusion_manual",))
        return bool(self._conclusion_manual)

    def protocol_schedule_conclusion_rebuild(self) -> None:
        self.calls.append(("schedule_conclusion",))

    def protocol_can_rebuild_conclusion(self) -> bool:
        self.calls.append(("can_rebuild",))
        return True

    def protocol_build_conclusion_text(self) -> str:
        self.calls.append(("build_conclusion",))
        return "C2"

    def protocol_set_conclusion_text(self, value: str) -> None:
        self.calls.append(("set_conclusion", str(value or "")))
        self.conclusion_text = str(value or "")

    def protocol_visible_sections(self):
        self.calls.append(("visible_sections",))
        return tuple(self.visible_sections)

    def protocol_get_section_text(self, section: str) -> str:
        self.calls.append(("section_text", section))
        return str(self.section_texts.get(section, ""))

    def protocol_get_conclusion_text(self) -> str:
        self.calls.append(("conclusion_text",))
        return self.conclusion_text

    def protocol_get_operation_medical_devices_text(self) -> str:
        self.calls.append(("operation_medical_devices_text",))
        return ""

    def protocol_get_conclusion_auto_findings(self):
        return list(self._conclusion_auto_findings)

    def protocol_set_conclusion_auto_findings(self, findings):
        self._conclusion_auto_findings = list(findings or [])

    def protocol_get_conclusion_auto_suffix(self):
        return str(self._conclusion_auto_suffix or "")

    def protocol_set_conclusion_auto_suffix(self, suffix: str):
        self._conclusion_auto_suffix = str(suffix or "")


class _StubContextWithSectionText(_StubContext):
    def __init__(self):
        super().__init__()
        self.section_texts["stomach"] = "Ручной текст."
        self._auto_findings = {"stomach": []}
        self._auto_suffix = {"stomach": ""}
        self.stomach_choice = "Норма"
        self.stomach_variants = {"Норма": "До: [CONTENT]"}
        self.defaults_by_section = {"stomach": {"CONTENT": "база"}}
        self.stomach_modules = {
            "M1": type(
                "MD",
                (),
                {
                    "name": "M1",
                    "conclusion": "M1",
                    "patches": [{"op": "append_field", "field": "CONTENT", "value": "находка"}],
                },
            )()
        }
        self.module_params = {"stomach": {}}

    def protocol_build_section_text(self, section: str, selected_modules=None) -> str:
        from endohelper.core.protocol_texts import apply_modules_for_section

        if section != "stomach":
            return ""
        selected = list(selected_modules or [])
        return apply_modules_for_section(
            section="stomach",
            base_text=self.stomach_variants[self.stomach_choice],
            selected_modules=selected,
            modules_by_section=({}, self.stomach_modules, {}),
            defaults_by_section=self.defaults_by_section,
            module_params_by_section=self.module_params,
        )

    def protocol_set_section_text(self, section: str, value: str) -> None:
        self.calls.append(("set_section_text", section, str(value)))
        self.section_texts[section] = str(value)

    def protocol_get_section_auto_findings(self, section: str):
        return list(self._auto_findings.get(section, []))

    def protocol_set_section_auto_findings(self, section: str, findings):
        self._auto_findings[section] = list(findings or [])

    def protocol_get_section_auto_suffix(self, section: str):
        return str(self._auto_suffix.get(section, ""))

    def protocol_set_section_auto_suffix(self, section: str, suffix: str):
        self._auto_suffix[section] = str(suffix or "")


class _StubContextWithGenericSection(_StubContext):
    def __init__(self, section: str):
        super().__init__()
        self._section = str(section or "").strip()
        self.section_texts[self._section] = "Manual text."
        self._auto_findings = {self._section: []}
        self._auto_suffix = {self._section: ""}
        self.defaults_by_section = {self._section: {"CONTENT": "base"}}
        self.modules_by_section = {
            "esophagus": {},
            "stomach": {},
            "duodenum": {},
        }
        self.modules_by_section[self._section] = {
            "M1": type(
                "MD",
                (),
                {
                    "name": "M1",
                    "conclusion": "M1",
                    "patches": [{"op": "append_field", "field": "CONTENT", "value": f"finding-{self._section}"}],
                },
            )()
        }
        self.module_params = {
            "esophagus": {},
            "stomach": {},
            "duodenum": {},
        }

    def protocol_build_section_text(self, section: str, selected_modules=None) -> str:
        from endohelper.core.protocol_texts import apply_modules_for_section

        if str(section or "").strip() != self._section:
            return ""
        selected = list(selected_modules or [])
        return apply_modules_for_section(
            section=self._section,
            base_text="Before: [CONTENT]",
            selected_modules=selected,
            modules_by_section=(
                self.modules_by_section["esophagus"],
                self.modules_by_section["stomach"],
                self.modules_by_section["duodenum"],
            ),
            defaults_by_section=self.defaults_by_section,
            module_params_by_section=self.module_params,
        )

    def protocol_set_section_text(self, section: str, value: str) -> None:
        self.calls.append(("set_section_text", section, str(value)))
        self.section_texts[section] = str(value)

    def protocol_get_section_auto_findings(self, section: str):
        return list(self._auto_findings.get(section, []))

    def protocol_set_section_auto_findings(self, section: str, findings):
        self._auto_findings[section] = list(findings or [])

    def protocol_get_section_auto_suffix(self, section: str):
        return str(self._auto_suffix.get(section, ""))

    def protocol_set_section_auto_suffix(self, section: str, suffix: str):
        self._auto_suffix[section] = str(suffix or "")


class TestProtocolController(unittest.TestCase):
    def test_controller_calls_context_contract(self):
        ctx = _StubContext()
        controller = ProtocolController(ctx)

        controller.load_text_variants()
        controller.reset_protocol_defaults()
        controller.reset_section_defaults("stomach")
        controller.rebuild_section_text("stomach", update_conclusion=False)
        controller.on_variant_selected("duodenum")
        controller.on_modules_changed("esophagus")
        controller.on_text_edited()
        controller.rebuild_conclusion()
        payload = controller.collect_protocol_texts()

        self.assertEqual(
            payload,
            {
                "EsophagusText": "E",
                "StomachText": "S",
                "DuodenumText": "",
                "ConclusionText": "C2",
                "OperationCourse": "",
                "OperationMedicalDevices": "",
            },
        )
        self.assertIn(("reset_section", "stomach"), ctx.calls)

    def test_on_modules_changed_skips_rebuild_for_manual_override(self):
        ctx = _StubContext()
        ctx.manual_override_by_section["esophagus"] = True
        controller = ProtocolController(ctx)

        controller.on_modules_changed("esophagus")

        self.assertIn(("is_section_manual", "esophagus"), ctx.calls)
        self.assertNotIn(("rebuild", "esophagus", True), ctx.calls)

    def test_repeated_finding_does_not_remove_manual_sentences(self):
        from endohelper.core.finding_forms import FindingModule, encode_rows

        ctx = _StubContextWithSectionText()
        form = {"fields": [{"key": "size", "type": "number", "label": "Размер"}],
                "description": "Находка. Размер [size] мм."}
        ctx.stomach_modules["Форма"] = FindingModule("Форма", "", [], form)
        ctx.selected_by_section["stomach"] = ["Форма"]
        ctx.manual_override_by_section["stomach"] = True
        controller = ProtocolController(ctx)
        ctx.module_params["stomach"]["Форма"] = {"__rows": encode_rows([{"size": "5"}] * 2)}
        controller.on_modules_changed("stomach")
        self.assertEqual(ctx.section_texts["stomach"].count("Размер 5 мм."), 2)
        ctx.section_texts["stomach"] += " Дополнение врача."
        ctx.module_params["stomach"]["Форма"] = {"__rows": encode_rows([{"size": "7"}])}
        controller.on_modules_changed("stomach")
        self.assertEqual(ctx.section_texts["stomach"],
                         "Ручной текст. Дополнение врача. Находка. Размер 7 мм.")
        ctx.selected_by_section["stomach"] = []
        controller.on_modules_changed("stomach")
        self.assertEqual(ctx.section_texts["stomach"], "Ручной текст. Дополнение врача.")

    def test_on_modules_changed_manual_text_kept_and_findings_appended(self):
        ctx = _StubContextWithSectionText()
        ctx.active_profile_id = "gastroscopy"
        ctx.selected_by_section["stomach"] = ["M1"]
        ctx.manual_override_by_section["stomach"] = True
        controller = ProtocolController(ctx)

        controller.on_modules_changed("stomach")

        self.assertTrue(ctx.section_texts["stomach"].startswith("Ручной текст."))
        self.assertIn("находка", ctx.section_texts["stomach"])
        self.assertIn(("schedule_conclusion",), ctx.calls)

    def test_on_modules_changed_manual_text_removes_finding_when_unchecked(self):
        ctx = _StubContextWithSectionText()
        ctx.active_profile_id = "gastroscopy"
        ctx.manual_override_by_section["stomach"] = True
        controller = ProtocolController(ctx)

        ctx.selected_by_section["stomach"] = ["M1"]
        controller.on_modules_changed("stomach")
        self.assertIn("находка", ctx.section_texts["stomach"])

        ctx.selected_by_section["stomach"] = []
        controller.on_modules_changed("stomach")
        self.assertEqual(ctx.section_texts["stomach"], "Ручной текст.")

    def test_on_modules_changed_uncheck_removes_finding_after_manual_edit(self):
        ctx = _StubContextWithSectionText()
        ctx.active_profile_id = "gastroscopy"
        ctx.manual_override_by_section["stomach"] = True
        ctx.stomach_modules["M1"].patches[0]["value"] = "АГПОД"
        controller = ProtocolController(ctx)

        ctx.selected_by_section["stomach"] = ["M1"]
        controller.on_modules_changed("stomach")
        self.assertIn("АГПОД", ctx.section_texts["stomach"])

        # Пользователь отредактировал текст вручную, встроив находку в фразу.
        ctx.section_texts["stomach"] = "Ручной текст, АГПОД выявлен."
        ctx.selected_by_section["stomach"] = []
        controller.on_modules_changed("stomach")

        self.assertNotIn("АГПОД", ctx.section_texts["stomach"])
        self.assertIn("Ручной текст", ctx.section_texts["stomach"])

    def test_uncheck_removes_edited_inline_finding_and_recheck_is_clean(self):
        base = "Before: base"
        full = "Before: base, finding"
        manual = "Before: base (manual)."

        pairs = ProtocolController._diff_replacement_pairs(base, full)
        merged, apply_meta = ProtocolController._apply_replacement_pairs_to_manual(manual, pairs)
        prev_items = [ProtocolController._encode_pair_marker(item or {}) for item in apply_meta]

        self.assertEqual(merged, "Before: base, finding (manual).")

        edited = "Before: base, edited finding (manual)."
        cleaned = ProtocolController._remove_previous_auto_findings(edited, prev_items, "")
        self.assertEqual(cleaned, "Before: base (manual).")

        reapplied, _applied_again = ProtocolController._apply_replacement_pairs_to_manual(cleaned, pairs)
        self.assertEqual(reapplied, "Before: base, finding (manual).")
        self.assertEqual(reapplied.count("finding"), 1)

    def test_manual_override_after_auto_module_keeps_markers_for_uncheck(self):
        ctx = _StubContextWithSectionText()
        ctx.active_profile_id = "gastroscopy"
        controller = ProtocolController(ctx)

        ctx.selected_by_section["stomach"] = ["M1"]
        ctx.section_texts["stomach"] = "До: база, исправленная находка (ручная правка)."

        controller.on_text_edited(section="stomach")
        self.assertTrue(ctx.manual_override_by_section["stomach"])
        self.assertTrue(ctx.protocol_get_section_auto_findings("stomach"))

        ctx.selected_by_section["stomach"] = []
        controller.on_modules_changed("stomach")
        self.assertEqual(ctx.section_texts["stomach"], "До: база (ручная правка).")

        ctx.selected_by_section["stomach"] = ["M1"]
        controller.on_modules_changed("stomach")
        self.assertEqual(ctx.section_texts["stomach"], "До: база, находка (ручная правка).")
        self.assertEqual(ctx.section_texts["stomach"].count("находка"), 1)

    def test_prefix_only_replacement_uncheck_restores_base_after_manual_edit(self):
        base = (
            "Просвет двенадцатиперстной кишки обычный, содержит светлую жидкость. Перистальтика нормальная.\n"
            "Слизистая оболочка бледно-розовая, ворсчинчатая. Область большого дуоденального сосочка не изменена."
        )
        full = (
            "Просвет двенадцатиперстной кишки обычный, содержит светлую жидкость. Перистальтика нормальная.\n"
            "Слизистая оболочка гиперемирована, отечна, с единичными/множественными эрозивными дефектами "
            "размерами до [cm] см. Область большого дуоденального сосочка не изменена."
        )
        edited = (
            "Просвет двенадцатиперстной кишки обычный, содержит светлую жидкость. Перистальтика нормальная.\n"
            "Слизистая оболочка гиперемирована, отечна, с222 единичными/множественными эрозивными дефектами "
            "размерами до [cm] см. Область большого дуоденального сосочка не изменена."
        )

        pairs = ProtocolController._diff_replacement_pairs(base, full)
        prev_items = [ProtocolController._encode_pair_marker(item or {}) for item in pairs]

        cleaned = ProtocolController._remove_previous_auto_findings(edited, prev_items, "")
        self.assertEqual(cleaned, base.replace("\n", " "))

        reapplied, _apply_meta = ProtocolController._apply_replacement_pairs_to_manual(cleaned, pairs)
        self.assertEqual(reapplied, full.replace("\n", " "))
        self.assertEqual(reapplied.count("гиперемирована, отечна"), 1)

    def test_apply_replacement_pairs_updates_all_changed_fragments(self):
        manual = "A x B y C"
        base = "A x B y C"
        full = "A x1 B y1 C"
        pairs = ProtocolController._diff_replacement_pairs(base, full)

        result, applied = ProtocolController._apply_replacement_pairs_to_manual(manual, pairs)

        self.assertEqual(result, "A x1 B y1 C")
        self.assertTrue(applied)

    def test_agpod_like_replacements_do_not_scatter_placeholders(self):
        base = (
            "Устье пищевода свободно проходимо. Просвет пищевода не изменен. "
            "Слизистая оболочка светло-розовая. Пищеводно-желудочный переход (ПЖП) и Z-линия "
            "определяются в типичном месте. Кардия смыкается, свободно проходима."
        )
        full = (
            "Устье пищевода свободно проходимо. Просвет пищевода не изменен. "
            "Слизистая оболочка светло-розовая. Пищеводно-желудочный переход (ПЖП) и Z-линия "
            "определяются на [cm] см выше [cm1] диафрагмального сужения. "
            "Кардия смыкается неполностью, свободно проходима."
        )
        manual = (
            "Устье пищеводаsss свободно проходимо. Просвет пищевода не изменен. "
            "Слизистая оболочка светло-розовая. Пищеводно-желудочный переход (ПЖП) и Z-линия "
            "определяются в типичном месте. Кардия смыкается, свободно проходима."
        )

        pairs = ProtocolController._diff_replacement_pairs(base, full)
        result, _applied = ProtocolController._apply_replacement_pairs_to_manual(manual, pairs)

        self.assertIn("Устье пищеводаsss", result)
        self.assertIn("на [cm] см выше [cm1] диафрагмального сужения", result)
        self.assertIn("смыкается неполностью", result)
        self.assertEqual(result.count("[cm1]"), 1)

    def test_agpod_replacement_inserts_phrase_when_typical_place_removed(self):
        base = (
            "Устье пищевода свободно проходимо. Просвет пищевода не изменен. "
            "Слизистая оболочка светло-розовая. Пищеводно-желудочный переход (ПЖП) и Z-линия "
            "определяются в типичном месте. Кардия смыкается, свободно проходима."
        )
        full = (
            "Устье пищевода свободно проходимо. Просвет пищевода не изменен. "
            "Слизистая оболочка светло-розовая. Пищеводно-желудочный переход (ПЖП) и Z-линия "
            "определяются на [cm] см выше [cm1] диафрагмального сужения. "
            "Кардия смыкается неполностью, свободно проходима."
        )
        manual = (
            "Устье пищеводаsss свободно проходимо. Просвет пищевода не изменен. "
            "Слизистая оболочка светло-розовая. Пищеводно-желудочный переход (ПЖП) и Z-линия "
            "определяются. Кардия смыкается, свободно проходима."
        )

        pairs = ProtocolController._diff_replacement_pairs(base, full)
        result, _applied = ProtocolController._apply_replacement_pairs_to_manual(manual, pairs)

        self.assertIn("Устье пищеводаsss", result)
        self.assertIn("определяются на [cm] см выше [cm1] диафрагмального сужения.", result)
        self.assertIn("Кардия смыкается неполностью, свободно проходима.", result)
        self.assertEqual(result.count("[cm1]"), 1)

    def test_manual_merge_applies_replace_and_append_in_one_cycle(self):
        base = (
            "Просвет желудка не изменен, содержит светлую мутную жидкость. Перистальтика обычная. "
            "Складки обычной формы, величины. Слизистая оболочка в теле — розовая, в антральном отделе — розовая. "
            "Привратник не изменен, смыкается."
        )
        full = (
            "Просвет желудка не изменен, содержит светлую мутную жидкость. Перистальтика обычная. "
            "Складки обычной формы, величины. Слизистая оболочка в теле — розовая, в антральном отделе — "
            "мелкопятнистая, с чередованием углубленных серо-белых участков с нормальными и гиперплазированными "
            "желудочными полями розово-красного цвета. Сосудистый рисунок резко выражен. "
            "Привратник не изменен, смыкается."
        )
        manual = (
            "Просвет желудкаыыы не изменен, содержит светлую мутную жидкость. Перистальтика обычная. "
            "Складки обычной формы, величины. Слизистая оболочка в теле — розовая, в антральном отделе — розовая. "
            "Привратник не изменен, смыкается."
        )

        pairs = ProtocolController._diff_replacement_pairs(base, full)
        replaced, apply_meta = ProtocolController._apply_replacement_pairs_to_manual(manual, pairs)
        merged, chunk_markers = ProtocolController._apply_missing_findings_in_template_order(
            replaced if replaced else manual,
            base,
            full,
            apply_meta,
        )

        self.assertIn("Просвет желудкаыыы", merged)
        self.assertIn("в теле — розовая, в антральном отделе — мелкопятнистая", merged)
        self.assertIn("Сосудистый рисунок резко выражен.", merged)
        self.assertLess(merged.find("Сосудистый рисунок резко выражен."), merged.find("Привратник не изменен"))
        self.assertTrue(chunk_markers)

    def test_reflux_set_field_with_manual_prefix_edit_does_not_duplicate_sentence(self):
        base = (
            "Просвет желудка не изменен, содержит светлую мутную жидкость. Перистальтика обычная. "
            "Складки обычной формы, величины. Слизистая оболочка в теле — розовая, в антральном отделе — розовая. "
            "Привратник не изменен, смыкается."
        )
        full = (
            "Просвет желудка не изменен, содержит светлую мутную жидкость и желчь. Перистальтика обычная. "
            "Складки обычной формы, величины. Слизистая оболочка в теле — розовая, в антральном отделе — розовая. "
            "Привратник не изменен, смыкается."
        )
        manual = (
            "Просвет желудкаfff не изменен, содержит светлую мутную жидкость. Перистальтика обычная. "
            "Складки обычной формы, величины. Слизистая оболочка в теле — розовая, в антральном отделе — розовая. "
            "Привратник не изменен, смыкается."
        )

        pairs = ProtocolController._diff_replacement_pairs(base, full)
        replaced, apply_meta = ProtocolController._apply_replacement_pairs_to_manual(manual, pairs)
        merged, _chunk_markers = ProtocolController._apply_missing_findings_in_template_order(
            replaced if replaced else manual,
            base,
            full,
            apply_meta,
            pairs=pairs,
        )

        self.assertIn("Просвет желудкаfff", merged)
        self.assertIn("содержит светлую мутную жидкость и желчь.", merged)
        self.assertEqual(merged.count("Просвет желудка"), 1)
        self.assertNotIn("Просвет желудка не изменен, содержит светлую мутную жидкость.", merged)

    def test_uncheck_reverts_replace_and_removes_inserted_chunk(self):
        base = (
            "Просвет желудка не изменен, содержит светлую мутную жидкость. Перистальтика обычная. "
            "Складки обычной формы, величины. Слизистая оболочка в теле — розовая, в антральном отделе — розовая. "
            "Привратник не изменен, смыкается."
        )
        full = (
            "Просвет желудка не изменен, содержит светлую мутную жидкость. Перистальтика обычная. "
            "Складки обычной формы, величины. Слизистая оболочка в теле — розовая, в антральном отделе — "
            "мелкопятнистая, с чередованием углубленных серо-белых участков с нормальными и гиперплазированными "
            "желудочными полями розово-красного цвета. Сосудистый рисунок резко выражен. "
            "Привратник не изменен, смыкается."
        )
        manual = (
            "Просвет желудкаыыы не изменен, содержит светлую мутную жидкость. Перистальтика обычная. "
            "Складки обычной формы, величины. Слизистая оболочка в теле — розовая, в антральном отделе — розовая. "
            "Привратник не изменен, смыкается."
        )

        pairs = ProtocolController._diff_replacement_pairs(base, full)
        replaced, apply_meta = ProtocolController._apply_replacement_pairs_to_manual(manual, pairs)
        merged, chunk_markers = ProtocolController._apply_missing_findings_in_template_order(
            replaced if replaced else manual,
            base,
            full,
            apply_meta,
        )
        prev_items = [ProtocolController._encode_pair_marker(item or {}) for item in apply_meta]
        prev_items.extend(list(chunk_markers or []))
        cleaned = ProtocolController._remove_previous_auto_findings(merged, prev_items, "")

        self.assertIn("Просвет желудкаыыы", cleaned)
        self.assertIn("в теле — розовая, в антральном отделе — розовая.", cleaned)
        self.assertNotIn("Сосудистый рисунок резко выражен.", cleaned)

    def test_repeated_toggle_is_idempotent(self):
        base = (
            "Просвет желудка не изменен, содержит светлую мутную жидкость. Перистальтика обычная. "
            "Складки обычной формы, величины. Слизистая оболочка в теле — розовая, в антральном отделе — розовая. "
            "Привратник не изменен, смыкается."
        )
        full = (
            "Просвет желудка не изменен, содержит светлую мутную жидкость. Перистальтика обычная. "
            "Складки обычной формы, величины. Слизистая оболочка в теле — розовая, в антральном отделе — "
            "мелкопятнистая, с чередованием углубленных серо-белых участков с нормальными и гиперплазированными "
            "желудочными полями розово-красного цвета. Сосудистый рисунок резко выражен. "
            "Привратник не изменен, смыкается."
        )
        state = (
            "Просвет желудкаыыы не изменен, содержит светлую мутную жидкость. Перистальтика обычная. "
            "Складки обычной формы, величины. Слизистая оболочка в теле — розовая, в антральном отделе — розовая. "
            "Привратник не изменен, смыкается."
        )
        pairs = ProtocolController._diff_replacement_pairs(base, full)

        for _ in range(3):
            replaced, apply_meta = ProtocolController._apply_replacement_pairs_to_manual(state, pairs)
            merged, chunk_markers = ProtocolController._apply_missing_findings_in_template_order(
                replaced if replaced else state,
                base,
                full,
                apply_meta,
            )
            self.assertIn("в антральном отделе — мелкопятнистая", merged)
            self.assertIn("Сосудистый рисунок резко выражен.", merged)
            self.assertNotIn("— .", merged)
            self.assertEqual(merged.count("Сосудистый рисунок резко выражен."), 1)

            prev_items = [ProtocolController._encode_pair_marker(item or {}) for item in apply_meta]
            prev_items.extend(list(chunk_markers or []))
            state = ProtocolController._remove_previous_auto_findings(merged, prev_items, "")

            self.assertIn("Просвет желудкаыыы", state)
            self.assertIn("в антральном отделе — розовая.", state)
            self.assertNotIn("Сосудистый рисунок резко выражен.", state)

    def test_anchored_pair_does_not_replace_unrelated_duplicate_token(self):
        manual = "Слизистая оболочка в теле — розовая, в антральном отделе —."
        pairs = [
            {
                "old": "розовая",
                "new": (
                    "мелкопятнистая, с чередованием углубленных серо-белых участков с нормальными и "
                    "гиперплазированными желудочными полями розово-красного цвета"
                ),
                "prefix": "Слизистая оболочка в теле — розовая, в антральном отделе — ",
                "suffix": "",
            }
        ]

        result, _applied = ProtocolController._apply_replacement_pairs_to_manual(manual, pairs)

        self.assertIn("в теле — розовая, в антральном отделе — мелкопятнистая", result)
        self.assertNotIn("в теле — мелкопятнистая", result)

    def test_on_modules_changed_manual_text_inserts_finding_in_placeholder_position(self):
        ctx = _StubContextWithSectionText()
        ctx.active_profile_id = "gastroscopy"
        ctx.manual_override_by_section["stomach"] = True
        ctx.section_texts["stomach"] = "До: база (ручная правка)."
        controller = ProtocolController(ctx)

        ctx.selected_by_section["stomach"] = ["M1"]
        controller.on_modules_changed("stomach")

        value = ctx.section_texts["stomach"]
        self.assertIn("находка", value)
        self.assertIn("До: база, находка", value)

    def test_manual_section_merge_works_for_all_endoscopy_profiles(self):
        cases = (
            ("gastroscopy", "esophagus"),
            ("gastroscopy", "stomach"),
            ("gastroscopy", "duodenum"),
            ("colonoscopy", "esophagus"),
            ("colonoscopy", "stomach"),
            ("colonoscopy", "duodenum"),
            ("bronchoscopy", "esophagus"),
            ("bronchoscopy", "stomach"),
        )
        for profile_id, section in cases:
            with self.subTest(profile=profile_id, section=section):
                ctx = _StubContextWithGenericSection(section)
                ctx.active_profile_id = profile_id
                ctx.manual_override_by_section[section] = True
                controller = ProtocolController(ctx)

                ctx.selected_by_section[section] = ["M1"]
                controller.on_modules_changed(section)
                value_with_finding = ctx.section_texts[section]
                self.assertIn("Manual text.", value_with_finding)
                self.assertIn(f"finding-{section}", value_with_finding)

                ctx.selected_by_section[section] = []
                controller.on_modules_changed(section)
                self.assertEqual(ctx.section_texts[section], "Manual text.")

    def test_merge_manual_with_findings_avoids_duplicate_append(self):
        merged = ProtocolController._merge_manual_with_findings(
            "Ручной текст. находка",
            "До: база",
            "До: база, находка",
        )
        self.assertEqual(merged, "Ручной текст. находка")

    def test_manual_conclusion_text_is_preserved_without_auto_sync(self):
        ctx = _StubContext()
        ctx._conclusion_manual = True
        ctx.conclusion_text = "Ручной текст."
        ctx._conclusion_auto_findings = []
        ctx._conclusion_auto_suffix = ""
        controller = ProtocolController(ctx)

        controller.on_modules_changed("esophagus")

        self.assertIn(("is_conclusion_manual",), ctx.calls)
        self.assertNotIn(("build_conclusion",), ctx.calls)
        self.assertEqual(ctx.conclusion_text, "Ручной текст.")
        self.assertEqual(ctx._conclusion_auto_findings, [])

    def test_manual_conclusion_uncheck_does_not_touch_text(self):
        ctx = _StubContext()
        ctx._conclusion_manual = True
        ctx.conclusion_text = "Ручной текст. C2"
        ctx._conclusion_auto_findings = ["C2"]
        ctx._conclusion_auto_suffix = ". C2"
        controller = ProtocolController(ctx)
        ctx.protocol_build_conclusion_text = lambda: ""

        controller.on_modules_changed("esophagus")

        self.assertEqual(ctx.conclusion_text, "Ручной текст. C2")

    def test_refresh_conclusion_on_demand_overwrites_manual_text(self):
        ctx = _StubContext()
        ctx._conclusion_manual = True
        ctx.conclusion_text = "Ручной текст. 222"
        controller = ProtocolController(ctx)

        controller.refresh_conclusion_on_demand()

        self.assertIn(("build_conclusion",), ctx.calls)
        self.assertEqual(ctx.conclusion_text, "C2")
        self.assertTrue(ctx._conclusion_manual)
        self.assertEqual(ctx._conclusion_auto_findings, [])
        self.assertEqual(ctx._conclusion_auto_suffix, "")


if __name__ == "__main__":
    unittest.main()

import os
import tempfile
import unittest
from unittest import mock

from endohelper.core.protocol_modules import ModuleDef
from endohelper.core.protocol_texts import NORMAL_WORD, DEFAULT_CONCLUSION_IF_ALL_NORMAL
from endohelper.ui.app_protocol import AppProtocolMixin


class _Var:
    def __init__(self, value=""):
        self._value = value

    def get(self):
        return self._value

    def set(self, value):
        self._value = value


class _Combo(dict):
    def __bool__(self):
        return True


class _TxtBuffer:
    def __init__(self, value=""):
        self._value = value

    def delete(self, *_args):
        self._value = ""

    def insert(self, *_args):
        value = _args[1] if len(_args) > 1 else ""
        self._value = value

    def get(self, *_args):
        return self._value


class _EditableTxt:
    def __init__(self, value="", insert_pos=None):
        self._value = str(value or "")
        self._insert_pos = len(self._value) if insert_pos is None else int(insert_pos)

    def index(self, name):
        if str(name) == "insert":
            pos = max(0, min(self._insert_pos, len(self._value)))
            return f"1.{pos}"
        return "1.0"

    def insert(self, index, value):
        raw = str(index or "")
        if raw.startswith("1."):
            try:
                pos = int(raw.split(".", 1)[1])
            except Exception:
                pos = len(self._value)
        else:
            pos = len(self._value)
        pos = max(0, min(pos, len(self._value)))
        text = str(value or "")
        self._value = self._value[:pos] + text + self._value[pos:]
        self._insert_pos = pos + len(text)

    def get(self, *_args):
        return self._value

    def focus_set(self):
        return None


class _EditableTxtWithUndo(_EditableTxt):
    def __init__(self, value="", insert_pos=None):
        super().__init__(value=value, insert_pos=insert_pos)
        self.undo_separators = 0

    def edit_separator(self):
        self.undo_separators += 1


class _DummyProtocolApp(AppProtocolMixin):
    def __init__(self, texts_dir: str):
        self.texts_dir_var = _Var(texts_dir)
        self.esophagus_choice = _Var("")
        self.stomach_choice = _Var("")
        self.duodenum_choice = _Var("")
        self.auto_conclusion_var = _Var(True)
        self.conclusion_dragdrop_enabled_var = _Var(True)
        self.conclusion_item_priority = {}

        self.cmb_esophagus = _Combo()
        self.cmb_stomach = _Combo()
        self.cmb_duodenum = _Combo()

        self.txt_esophagus = None
        self.txt_stomach = None
        self.txt_duodenum = None
        self.txt_conclusion = None

        self.modules_vars = {"esophagus": {}, "stomach": {}, "duodenum": {}}
        self.selected_modules = {"esophagus": [], "stomach": [], "duodenum": []}
        self.insert_modules_applied = {"esophagus": [], "stomach": [], "duodenum": []}
        self.module_params = {"esophagus": {}, "stomach": {}, "duodenum": {}}
        self.module_param_vars = {"esophagus": {}, "stomach": {}, "duodenum": {}}
        self.module_param_entries = {"esophagus": {}, "stomach": {}, "duodenum": {}}

        self.esophagus_variants = {}
        self.stomach_variants = {}
        self.duodenum_variants = {}
        self.esophagus_modules = {}
        self.stomach_modules = {}
        self.duodenum_modules = {}
        self.defaults_by_section = {}
        self._section_text_cache = {"old": "value"}

        self.saved = 0
        self.queued_saves = 0
        self.rendered = []
        self.rebuilt = []
        self.conclusion_rebuilds = 0
        self.logs = []
        self.visible_sections = ("esophagus", "stomach", "duodenum")
        self.section_template_files = {}
        self.section_module_files = {}

    def save_settings(self):
        self.saved += 1

    def queue_settings_save(self):
        self.queued_saves += 1

    def _render_modules_checkboxes(self, section: str):
        self.rendered.append(section)

    def rebuild_section_text(self, section: str, update_conclusion: bool = True):
        self.rebuilt.append((section, update_conclusion))

    def rebuild_conclusion(self):
        self.conclusion_rebuilds += 1

    def log_info(self, msg: str):
        self.logs.append(msg)

    def _get_visible_sections(self):
        return self.visible_sections

    def _get_section_template_files(self):
        return self.section_template_files

    def _get_section_module_files(self):
        return self.section_module_files


class TestUiProtocolMixin(unittest.TestCase):
    def test_resolve_texts_dir_fallback_saves_settings(self):
        app = _DummyProtocolApp(texts_dir=r"Z:\missing\protocol_texts_gastroscopy")

        with mock.patch(
            "endohelper.ui.protocol_assets.ensure_protocol_texts_near_exe",
            return_value=r"D:\app\protocol_texts_gastroscopy",
        ), mock.patch(
            "endohelper.ui.protocol_assets.normalize_path", side_effect=lambda p: p
        ):
            resolved = app._resolve_texts_dir()

        self.assertEqual(resolved, r"D:\app\protocol_texts_gastroscopy")
        self.assertEqual(app.texts_dir_var.get(), r"D:\app\protocol_texts_gastroscopy")
        self.assertEqual(app.saved, 1)

    def test_selected_modules_by_section(self):
        app = _DummyProtocolApp(texts_dir="")
        app.modules_vars = {
            "esophagus": {"A": _Var(True), "B": _Var(False)},
            "stomach": {"S1": _Var(True)},
            "duodenum": {"D1": _Var(False), "D2": _Var(True)},
        }
        app.insert_modules_applied = {
            "esophagus": ["I1"],
            "stomach": ["I2"],
            "duodenum": [],
        }

        selected = app._selected_modules_by_section()

        self.assertEqual(selected["esophagus"], ["A", "I1"])
        self.assertEqual(selected["stomach"], ["S1", "I2"])
        self.assertEqual(selected["duodenum"], ["D2"])

    def test_load_text_variants_refreshes_ui_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = _DummyProtocolApp(texts_dir=tmp)

            loaded = (
                (
                    {NORMAL_WORD: "E normal", "E var": "E custom"},
                    {NORMAL_WORD: "S normal"},
                    {NORMAL_WORD: "D normal"},
                ),
                (
                    {"Emod": object()},
                    {"Smod": object()},
                    {"Dmod": object()},
                ),
                {"esophagus": {"X": "1"}},
            )

            with mock.patch("endohelper.ui.protocol_assets.load_protocol_assets", return_value=loaded) as load_mock:
                app.load_text_variants()

            self.assertEqual(app.cmb_esophagus.get("values"), [NORMAL_WORD, "E var"])
            self.assertEqual(app.cmb_stomach.get("values"), [NORMAL_WORD])
            self.assertEqual(app.cmb_duodenum.get("values"), [NORMAL_WORD])
            self.assertEqual(app.esophagus_choice.get(), NORMAL_WORD)
            self.assertEqual(app.stomach_choice.get(), NORMAL_WORD)
            self.assertEqual(app.duodenum_choice.get(), NORMAL_WORD)
            self.assertEqual(app._section_text_cache, {})
            self.assertEqual(app.rendered, ["esophagus", "stomach", "duodenum"])
            self.assertEqual(
                app.rebuilt,
                [("esophagus", False), ("stomach", False), ("duodenum", False)],
            )
            self.assertEqual(app.conclusion_rebuilds, 1)
            self.assertTrue(app.logs)
            load_mock.assert_called_once_with(
                tmp,
                section_template_files={},
                section_module_files={},
            )

    def test_load_text_variants_uses_profile_template_file_map(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = _DummyProtocolApp(texts_dir=tmp)
            app.section_template_files = {"esophagus": "rectum.txt"}

            loaded = (({}, {}, {}), ({}, {}, {}), {})
            with mock.patch("endohelper.ui.protocol_assets.load_protocol_assets", return_value=loaded) as load_mock:
                app.load_text_variants()

            load_mock.assert_called_once_with(
                tmp,
                section_template_files={"esophagus": "rectum.txt"},
                section_module_files={},
            )

    def test_load_text_variants_uses_profile_module_file_map(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = _DummyProtocolApp(texts_dir=tmp)
            app.section_module_files = {"esophagus": "rectum_modules.json"}

            loaded = (({}, {}, {}), ({}, {}, {}), {})
            with mock.patch("endohelper.ui.protocol_assets.load_protocol_assets", return_value=loaded) as load_mock:
                app.load_text_variants()

            load_mock.assert_called_once_with(
                tmp,
                section_template_files={},
                section_module_files={"esophagus": "rectum_modules.json"},
            )

    def test_load_text_variants_applies_base_default_from_defaults_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = _DummyProtocolApp(texts_dir=tmp)

            loaded = (
                (
                    {NORMAL_WORD: "E normal", "E var": "E custom"},
                    {NORMAL_WORD: "S normal", "S var": "S custom"},
                    {NORMAL_WORD: "D normal"},
                ),
                ({}, {}, {}),
                {"__base_default__": {"stomach": "S var"}},
            )

            with mock.patch("endohelper.ui.protocol_assets.load_protocol_assets", return_value=loaded):
                app.load_text_variants()

            self.assertEqual(app.stomach_choice.get(), "S var")

    def test_load_text_variants_preserving_texts_keeps_current_buffers(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = _DummyProtocolApp(texts_dir=tmp)
            app.txt_esophagus = _TxtBuffer("Ручной пищевод")
            app.txt_stomach = _TxtBuffer("Ручной желудок")
            app.txt_duodenum = _TxtBuffer("Ручная ДПК")
            app.txt_conclusion = _TxtBuffer("Ручное заключение")
            app.esophagus_choice.set(NORMAL_WORD)
            app.stomach_choice.set(NORMAL_WORD)
            app.duodenum_choice.set(NORMAL_WORD)

            loaded = (
                (
                    {NORMAL_WORD: "E normal", "E var": "E custom"},
                    {NORMAL_WORD: "S normal"},
                    {NORMAL_WORD: "D normal"},
                ),
                (
                    {"Emod": object()},
                    {"Smod": object()},
                    {"Dmod": object()},
                ),
                {"esophagus": {"X": "1"}},
            )

            with mock.patch("endohelper.ui.protocol_assets.load_protocol_assets", return_value=loaded) as load_mock:
                app.load_text_variants_preserving_texts()

            self.assertEqual(app.txt_esophagus.get("1.0", "end"), "Ручной пищевод")
            self.assertEqual(app.txt_stomach.get("1.0", "end"), "Ручной желудок")
            self.assertEqual(app.txt_duodenum.get("1.0", "end"), "Ручная ДПК")
            self.assertEqual(app.txt_conclusion.get("1.0", "end"), "Ручное заключение")
            self.assertEqual(app.rebuilt, [])
            self.assertEqual(app.conclusion_rebuilds, 0)
            self.assertEqual(app.rendered, ["esophagus", "stomach", "duodenum"])
            load_mock.assert_called_once_with(
                tmp,
                section_template_files={},
                section_module_files={},
            )

    def test_protocol_reset_section_defaults_resets_only_target_section(self):
        app = _DummyProtocolApp(texts_dir="")
        app.txt_esophagus = _TxtBuffer("Оставить пищевод")
        app.txt_stomach = _TxtBuffer("Ручной желудок")
        app.txt_duodenum = _TxtBuffer("Оставить ДПК")
        app.txt_conclusion = _TxtBuffer("Заключение")
        app.esophagus_choice.set(NORMAL_WORD)
        app.stomach_choice.set(NORMAL_WORD)
        app.duodenum_choice.set(NORMAL_WORD)
        app.esophagus_variants = {NORMAL_WORD: "Пищевод: [CONTENT]"}
        app.stomach_variants = {NORMAL_WORD: "Желудок: [CONTENT]"}
        app.duodenum_variants = {NORMAL_WORD: "ДПК: [CONTENT]"}
        app.defaults_by_section = {
            "esophagus": {"CONTENT": "без особенностей"},
            "stomach": {"CONTENT": "база"},
            "duodenum": {"CONTENT": "без особенностей"},
        }
        app.modules_vars["stomach"] = {"M1": _Var(True)}
        app.selected_modules["stomach"] = ["M1"]
        app.insert_modules_applied["stomach"] = ["Insert"]
        app.module_params["stomach"] = {"M1": {"cm": "12"}}
        app.module_param_vars["stomach"] = {"M1": {"cm": _Var("12")}}
        app._manual_section_overrides = {"esophagus": False, "stomach": True, "duodenum": False}

        app.protocol_reset_section_defaults("stomach")

        self.assertEqual(app.txt_esophagus.get("1.0", "end"), "Оставить пищевод")
        self.assertEqual(app.txt_duodenum.get("1.0", "end"), "Оставить ДПК")
        self.assertEqual(app.txt_stomach.get("1.0", "end"), "Желудок: база")
        self.assertFalse(app.modules_vars["stomach"]["M1"].get())
        self.assertEqual(app.selected_modules["stomach"], [])
        self.assertEqual(app.insert_modules_applied["stomach"], [])
        self.assertEqual(app.module_params["stomach"], {})
        self.assertEqual(app.module_param_vars["stomach"]["M1"]["cm"].get(), "")
        self.assertFalse(app.protocol_is_section_manual_override("stomach"))
        self.assertEqual(app.conclusion_rebuilds, 1)

    def test_on_modules_changed_prefers_debounced_save(self):
        app = _DummyProtocolApp(texts_dir="")
        app.modules_vars = {
            "esophagus": {"A": _Var(True), "B": _Var(False)},
            "stomach": {},
            "duodenum": {},
        }
        app.selected_modules = {"esophagus": [], "stomach": [], "duodenum": []}

        app.on_modules_changed("esophagus")

        self.assertEqual(app.selected_modules["esophagus"], ["A"])
        self.assertEqual(app.queued_saves, 1)
        self.assertEqual(app.saved, 0)

    def test_on_modules_changed_does_not_rebuild_manual_overridden_section(self):
        for profile_id in ("operation", "gastroscopy", "colonoscopy", "bronchoscopy"):
            with self.subTest(profile=profile_id):
                app = _DummyProtocolApp(texts_dir="")
                app.modules_vars = {
                    "esophagus": {"A": _Var(True)},
                    "stomach": {},
                    "duodenum": {},
                }
                app.active_profile_id = profile_id
                app._manual_section_overrides = {"esophagus": True, "stomach": False, "duodenum": False}
                app.protocol_rebuild_section_text = lambda section, update_conclusion=True: app.rebuilt.append(
                    (section, bool(update_conclusion))
                )

                app.on_modules_changed("esophagus")

                self.assertEqual(app.selected_modules["esophagus"], ["A"])
                self.assertEqual(app.rebuilt, [])
                self.assertEqual(app.conclusion_rebuilds, 1)

    def test_on_modules_changed_appends_findings_to_manual_section_text(self):
        app = _DummyProtocolApp(texts_dir="")
        app.active_profile_id = "gastroscopy"
        app.txt_stomach = _TxtBuffer("Ручной текст.")
        app.stomach_choice.set(NORMAL_WORD)
        app.stomach_variants = {NORMAL_WORD: "До: [CONTENT]"}
        app.defaults_by_section = {"stomach": {"CONTENT": "база"}}
        app.stomach_modules = {
            "M1": ModuleDef(
                name="M1",
                conclusion="M1",
                patches=[{"op": "append_field", "field": "CONTENT", "value": "находка"}],
            )
        }
        app.modules_vars = {
            "esophagus": {},
            "stomach": {"M1": _Var(True)},
            "duodenum": {},
        }
        app._manual_section_overrides = {"esophagus": False, "stomach": True, "duodenum": False}

        app.on_modules_changed("stomach")

        self.assertEqual(app.rebuilt, [])
        self.assertEqual(app.conclusion_rebuilds, 1)
        self.assertIn("Ручной текст.", app.txt_stomach.get("1.0", "end"))
        self.assertIn("находка", app.txt_stomach.get("1.0", "end"))

    def test_on_modules_changed_uncheck_removes_auto_finding_keeps_manual_text(self):
        app = _DummyProtocolApp(texts_dir="")
        app.active_profile_id = "gastroscopy"
        app.txt_stomach = _TxtBuffer("Ручной текст.")
        app.stomach_choice.set(NORMAL_WORD)
        app.stomach_variants = {NORMAL_WORD: "До: [CONTENT]"}
        app.defaults_by_section = {"stomach": {"CONTENT": "база"}}
        app.stomach_modules = {
            "M1": ModuleDef(
                name="M1",
                conclusion="M1",
                patches=[{"op": "append_field", "field": "CONTENT", "value": "находка"}],
            )
        }
        app.modules_vars = {
            "esophagus": {},
            "stomach": {"M1": _Var(True)},
            "duodenum": {},
        }
        app._manual_section_overrides = {"esophagus": False, "stomach": True, "duodenum": False}

        app.on_modules_changed("stomach")
        self.assertIn("находка", app.txt_stomach.get("1.0", "end"))

        app.modules_vars["stomach"]["M1"].set(False)
        app.on_modules_changed("stomach")
        self.assertEqual(app.txt_stomach.get("1.0", "end"), "Ручной текст.")

    def test_manual_conclusion_override_blocks_auto_rebuild(self):
        app = _DummyProtocolApp(texts_dir="")
        app.txt_conclusion = _TxtBuffer("manual")
        app.active_profile_id = "gastroscopy"

        app.on_text_edited(is_conclusion=True)
        with mock.patch("endohelper.ui.protocol_runtime.build_protocol_conclusion_text", return_value="AUTO"):
            AppProtocolMixin.rebuild_conclusion(app)

        self.assertEqual(app.txt_conclusion.get("1.0", "end"), "manual")

    def test_refresh_conclusion_on_demand_updates_manual_conclusion_only_explicitly(self):
        app = _DummyProtocolApp(texts_dir="")
        app.txt_conclusion = _TxtBuffer("manual")
        app.active_profile_id = "gastroscopy"

        app.on_text_edited(is_conclusion=True)
        with mock.patch("endohelper.ui.protocol_runtime.build_protocol_conclusion_text", return_value="AUTO"):
            AppProtocolMixin.refresh_conclusion_on_demand(app)

        self.assertEqual(app.txt_conclusion.get("1.0", "end"), "AUTO")
        self.assertTrue(app.protocol_is_conclusion_manual_override())

    def test_conclusion_dragdrop_is_forced_off_in_operation_mode(self):
        app = _DummyProtocolApp(texts_dir="")
        app._is_operation_mode = lambda: True
        self.assertFalse(AppProtocolMixin._is_conclusion_dragdrop_enabled(app))

        app._is_operation_mode = lambda: False
        app.conclusion_dragdrop_enabled_var.set(True)
        self.assertTrue(AppProtocolMixin._is_conclusion_dragdrop_enabled(app))
        app.conclusion_dragdrop_enabled_var.set(False)
        self.assertFalse(AppProtocolMixin._is_conclusion_dragdrop_enabled(app))

    def test_variant_selection_clears_section_manual_override(self):
        app = _DummyProtocolApp(texts_dir="")
        app._manual_section_overrides = {"esophagus": True, "stomach": False, "duodenum": False}

        app.on_esophagus_select()

        self.assertFalse(app.protocol_is_section_manual_override("esophagus"))

    def test_sections_follow_visible_profile_sections(self):
        app = _DummyProtocolApp(texts_dir="")
        app.visible_sections = ("esophagus", "stomach")
        self.assertEqual(app._sections(), ("esophagus", "stomach"))

    def test_collect_protocol_texts_ignores_hidden_sections(self):
        class _Txt:
            def __init__(self, text):
                self._text = text

            def get(self, *_args):
                return self._text

        app = _DummyProtocolApp(texts_dir="")
        app.visible_sections = ("esophagus", "stomach")
        app.txt_esophagus = _Txt("E\n")
        app.txt_stomach = _Txt("S\n")
        app.txt_duodenum = _Txt("D\n")
        app.txt_conclusion = _Txt("C\n")

        data = app.collect_protocol_texts()
        self.assertEqual(data["EsophagusText"], "E")
        self.assertEqual(data["StomachText"], "S")
        self.assertEqual(data["DuodenumText"], "")
        self.assertEqual(data["ConclusionText"], "C")
        self.assertEqual(data["OperationCourse"], "")

    def test_rebuild_conclusion_colonoscopy_without_modules_uses_default(self):
        app = _DummyProtocolApp(texts_dir="")
        app.active_profile_id = "colonoscopy"
        app.txt_conclusion = _TxtBuffer("old")
        app.esophagus_choice.set("Норма")
        app.stomach_choice.set("Норма")
        app.duodenum_choice.set("Купол")

        with mock.patch(
            "endohelper.ui.protocol_runtime.build_protocol_conclusion_text",
            return_value=DEFAULT_CONCLUSION_IF_ALL_NORMAL,
        ) as conc_mock:
            AppProtocolMixin.rebuild_conclusion(app)

        self.assertEqual(app.txt_conclusion.get("1.0", "end"), DEFAULT_CONCLUSION_IF_ALL_NORMAL)
        conc_mock.assert_called_once()

    def test_rebuild_conclusion_bronchoscopy_without_modules_uses_default(self):
        app = _DummyProtocolApp(texts_dir="")
        app.active_profile_id = "bronchoscopy"
        app.visible_sections = ("esophagus", "stomach")
        app.txt_conclusion = _TxtBuffer("old")
        app.esophagus_choice.set("Любой")
        app.stomach_choice.set("Любой")

        with mock.patch(
            "endohelper.ui.protocol_runtime.build_protocol_conclusion_text",
            return_value=DEFAULT_CONCLUSION_IF_ALL_NORMAL,
        ) as conc_mock:
            AppProtocolMixin.rebuild_conclusion(app)

        self.assertEqual(app.txt_conclusion.get("1.0", "end"), DEFAULT_CONCLUSION_IF_ALL_NORMAL)
        conc_mock.assert_called_once()

    def test_rebuild_conclusion_colonoscopy_uses_opted_in_alias_without_modules(self):
        app = _DummyProtocolApp(texts_dir="")
        app.active_profile_id = "colonoscopy"
        app.txt_conclusion = _TxtBuffer("old")
        app.esophagus_choice.set(NORMAL_WORD)
        app.stomach_choice.set("Operated")
        app.duodenum_choice.set(NORMAL_WORD)
        app.conclusion_aliases_by_section = {
            "stomach": {"Operated": "Operated stomach"},
        }

        with mock.patch("endohelper.ui.protocol_runtime.build_protocol_conclusion_text", return_value="Operated stomach.") as conc_mock:
            AppProtocolMixin.rebuild_conclusion(app)

        self.assertEqual(app.txt_conclusion.get("1.0", "end"), "Operated stomach.")
        conc_mock.assert_called_once_with(
            active_profile_id="colonoscopy",
            visible_sections=("esophagus", "stomach", "duodenum"),
            section_choices={"esophagus": NORMAL_WORD, "stomach": "Operated", "duodenum": NORMAL_WORD},
            selected_modules_by_section={"esophagus": [], "stomach": [], "duodenum": []},
            modules_by_section=({}, {}, {}),
            module_params_by_section={"esophagus": {}, "stomach": {}, "duodenum": {}},
            conclusion_aliases_by_section={"stomach": {"Operated": "Operated stomach"}},
            conclusion_priority={},
        )

    def test_rebuild_conclusion_gastroscopy_stays_service_driven(self):
        app = _DummyProtocolApp(texts_dir="")
        app.active_profile_id = "gastroscopy"
        app.txt_conclusion = _TxtBuffer("old")
        app.esophagus_choice.set("Варикоз")
        app.stomach_choice.set(NORMAL_WORD)
        app.duodenum_choice.set(NORMAL_WORD)

        with mock.patch("endohelper.ui.protocol_runtime.build_protocol_conclusion_text", return_value="Service result") as conc_mock:
            AppProtocolMixin.rebuild_conclusion(app)

        self.assertEqual(app.txt_conclusion.get("1.0", "end"), "Service result")
        conc_mock.assert_called_once()

    def test_rebuild_conclusion_is_disabled_for_operation_mode(self):
        app = _DummyProtocolApp(texts_dir="")
        app.active_profile_id = "operation"
        app._is_operation_mode = lambda: True
        app.txt_conclusion = _TxtBuffer("Описание из базы")

        with mock.patch("endohelper.ui.protocol_runtime.build_protocol_conclusion_text", return_value="AUTOGEN") as conc_mock:
            AppProtocolMixin.rebuild_conclusion(app)

        self.assertEqual(app.txt_conclusion.get("1.0", "end"), "Описание из базы")
        conc_mock.assert_not_called()


    def test_rebuild_conclusion_applies_saved_priority_order(self):
        app = _DummyProtocolApp(texts_dir="")
        app.active_profile_id = "gastroscopy"
        app.txt_conclusion = _TxtBuffer("old")
        app.conclusion_item_priority = {"атрофия": 1, "гастрит": 0}
        app.esophagus_choice.set("Varicose")
        app.stomach_choice.set(NORMAL_WORD)
        app.duodenum_choice.set(NORMAL_WORD)

        with mock.patch("endohelper.ui.protocol_runtime.build_protocol_conclusion_text", return_value="Гастрит. Атрофия."):
            AppProtocolMixin.rebuild_conclusion(app)

        self.assertEqual(app.txt_conclusion.get("1.0", "end"), "Гастрит. Атрофия.")


    def test_on_insert_module_clicked_inserts_at_cursor(self):
        app = _DummyProtocolApp(texts_dir="")
        app.txt_stomach = _EditableTxtWithUndo("AB", insert_pos=1)
        app.stomach_modules = {
            "InsertMod": type(
                "MD",
                (),
                {
                    "name": "InsertMod",
                    "conclusion": "",
                    "patches": [{"op": "insert_text", "value": "X"}],
                },
            )()
        }
        app.module_params["stomach"] = {"InsertMod": {}}

        AppProtocolMixin.on_insert_module_clicked(app, "stomach", "InsertMod")
        self.assertEqual(app.txt_stomach.get("1.0", "end"), "AXB")
        self.assertEqual(app.txt_stomach.undo_separators, 2)

    def test_insert_module_param_change_rebuilds_conclusion_when_applied(self):
        app = _DummyProtocolApp(texts_dir="")
        app.insert_modules_applied["stomach"] = ["InsertMod"]
        app.module_params["stomach"] = {}
        app.modules_vars["stomach"] = {}
        var = _Var("0-Is")

        AppProtocolMixin._on_module_param_changed(
            app,
            section="stomach",
            name="InsertMod",
            param_key="txt",
            var=var,
            cb=None,
        )
        self.assertEqual(app.module_params["stomach"]["InsertMod"]["txt"], "0-Is")
        self.assertEqual(app.conclusion_rebuilds, 1)

    def test_checked_module_param_change_rebuilds_section_when_no_manual_override(self):
        app = _DummyProtocolApp(texts_dir="")
        app.modules_vars["stomach"] = {"M1": _Var(True)}
        app.module_params["stomach"] = {}
        app._manual_section_overrides = {"esophagus": False, "stomach": False, "duodenum": False}
        var = _Var("12")

        AppProtocolMixin._on_module_param_changed(
            app,
            section="stomach",
            name="M1",
            param_key="cm",
            var=var,
            cb=None,
        )

        self.assertEqual(app.module_params["stomach"]["M1"]["cm"], "12")
        self.assertEqual(app.rebuilt, [("stomach", True)])
        self.assertEqual(app.conclusion_rebuilds, 0)

    def test_checked_module_param_change_preserves_manual_section_text(self):
        app = _DummyProtocolApp(texts_dir="")
        app.modules_vars["stomach"] = {"M1": _Var(True)}
        app.module_params["stomach"] = {}
        app._manual_section_overrides = {"esophagus": False, "stomach": True, "duodenum": False}
        var = _Var("12")

        AppProtocolMixin._on_module_param_changed(
            app,
            section="stomach",
            name="M1",
            param_key="cm",
            var=var,
            cb=None,
        )

        self.assertEqual(app.module_params["stomach"]["M1"]["cm"], "12")
        self.assertEqual(app.rebuilt, [])
        self.assertEqual(app.conclusion_rebuilds, 1)

    def test_manual_merge_and_uncheck_remove_for_realistic_profile_texts(self):
        def _set_section_context(target_app, section_name, manual_text, base_text, finding_text):
            setattr(target_app, f"txt_{section_name}", _TxtBuffer(manual_text))
            getattr(target_app, f"{section_name}_choice").set(NORMAL_WORD)
            getattr(target_app, f"{section_name}_variants").clear()
            getattr(target_app, f"{section_name}_variants")[NORMAL_WORD] = f"Описание: [CONTENT]"
            target_app.defaults_by_section = {section_name: {"CONTENT": base_text}}
            setattr(
                target_app,
                f"{section_name}_modules",
                {
                    "M1": ModuleDef(
                        name="M1",
                        conclusion="M1",
                        patches=[{"op": "append_field", "field": "CONTENT", "value": finding_text}],
                    )
                },
            )
            target_app.modules_vars = {"esophagus": {}, "stomach": {}, "duodenum": {}}
            target_app.modules_vars[section_name] = {"M1": _Var(True)}
            target_app._manual_section_overrides = {"esophagus": False, "stomach": False, "duodenum": False}
            target_app._manual_section_overrides[section_name] = True

        cases = (
            (
                "gastroscopy",
                "esophagus",
                "\u0423\u0441\u0442\u044c\u0435 \u043f\u0438\u0449\u0435\u0432\u043e\u0434\u0430 sss \u0441\u0432\u043e\u0431\u043e\u0434\u043d\u043e \u043f\u0440\u043e\u0445\u043e\u0434\u0438\u043c\u043e.",
                "\u0423\u0441\u0442\u044c\u0435 \u043f\u0438\u0449\u0435\u0432\u043e\u0434\u0430 \u0441\u0432\u043e\u0431\u043e\u0434\u043d\u043e \u043f\u0440\u043e\u0445\u043e\u0434\u0438\u043c\u043e.",
                "\u041f\u0416\u041f \u0438 Z-\u043b\u0438\u043d\u0438\u044f \u043d\u0430 [cm] \u0441\u043c \u0432\u044b\u0448\u0435 [cm1].",
            ),
            (
                "gastroscopy",
                "stomach",
                "\u0421\u043b\u0438\u0437\u0438\u0441\u0442\u0430\u044f \u0436\u0435\u043b\u0443\u0434\u043a\u0430 \u0440\u043e\u0437\u043e\u0432\u0430\u044f, \u0431\u0435\u0437 \u044d\u0440\u043e\u0437\u0438\u0439.",
                "\u0421\u043b\u0438\u0437\u0438\u0441\u0442\u0430\u044f \u0436\u0435\u043b\u0443\u0434\u043a\u0430 \u0440\u043e\u0437\u043e\u0432\u0430\u044f.",
                "\u0410\u043d\u0442\u0440\u0443\u043c: \u043e\u0447\u0430\u0433\u043e\u0432\u0430\u044f \u0433\u0438\u043f\u0435\u0440\u0435\u043c\u0438\u044f.",
            ),
            (
                "colonoscopy",
                "esophagus",
                "\u041f\u0440\u044f\u043c\u0430\u044f \u043a\u0438\u0448\u043a\u0430: \u0441\u0442\u0435\u043d\u043a\u0430 \u044d\u043b\u0430\u0441\u0442\u0438\u0447\u043d\u0430.",
                "\u041f\u0440\u044f\u043c\u0430\u044f \u043a\u0438\u0448\u043a\u0430 \u0431\u0435\u0437 \u043e\u0441\u043e\u0431\u0435\u043d\u043d\u043e\u0441\u0442\u0435\u0439.",
                "\u0413\u0435\u043c\u043e\u0440\u0440\u043e\u0438\u0434\u0430\u043b\u044c\u043d\u044b\u0435 \u0443\u0437\u043b\u044b \u0434\u043e 0.4 \u0441\u043c.",
            ),
            (
                "colonoscopy",
                "stomach",
                "\u041e\u0431\u043e\u0434\u043e\u0447\u043d\u0430\u044f \u043a\u0438\u0448\u043a\u0430: \u0440\u0443\u0447\u043d\u0430\u044f \u043f\u0440\u0430\u0432\u043a\u0430 \u043e\u0441\u043c\u043e\u0442\u0440\u0430.",
                "\u041e\u0431\u043e\u0434\u043e\u0447\u043d\u0430\u044f \u043a\u0438\u0448\u043a\u0430 \u0431\u0435\u0437 \u043f\u0430\u0442\u043e\u043b\u043e\u0433\u0438\u0438.",
                "\u0414\u0438\u0432\u0435\u0440\u0442\u0438\u043a\u0443\u043b\u044b \u0432 \u0441\u0438\u0433\u043c\u0435.",
            ),
            (
                "bronchoscopy",
                "esophagus",
                "\u0422\u0440\u0430\u0445\u0435\u044f: \u0440\u0443\u0447\u043d\u043e\u0439 \u0442\u0435\u043a\u0441\u0442 \u0431\u0435\u0437 \u0441\u0442\u0435\u043d\u043e\u0437\u0430.",
                "\u0422\u0440\u0430\u0445\u0435\u044f \u0441\u0432\u043e\u0431\u043e\u0434\u043d\u0430.",
                "\u0413\u0438\u043f\u0435\u0440\u0435\u043c\u0438\u044f \u0431\u0438\u0444\u0443\u0440\u043a\u0430\u0446\u0438\u0438.",
            ),
            (
                "bronchoscopy",
                "stomach",
                "\u0411\u0440\u043e\u043d\u0445\u0438: \u043f\u0440\u043e\u0441\u0432\u0435\u0442 \u0441\u043e\u0445\u0440\u0430\u043d\u0435\u043d, \u0440\u0443\u0447\u043d\u0430\u044f \u043f\u0440\u0430\u0432\u043a\u0430.",
                "\u0413\u043b\u0430\u0432\u043d\u044b\u0435 \u0431\u0440\u043e\u043d\u0445\u0438 \u0441\u0432\u043e\u0431\u043e\u0434\u043d\u044b.",
                "\u0413\u0443\u0441\u0442\u0430\u044f \u0441\u043b\u0438\u0437\u044c \u0432 \u043f\u0440\u0430\u0432\u043e\u043c \u043d\u0438\u0436\u043d\u0435\u0434\u043e\u043b\u0435\u0432\u043e\u043c \u0431\u0440\u043e\u043d\u0445\u0435.",
            ),
        )

        for profile_id, section, manual_text, base_text, finding_text in cases:
            with self.subTest(profile=profile_id, section=section):
                app = _DummyProtocolApp(texts_dir="")
                app.active_profile_id = profile_id
                if profile_id == "bronchoscopy":
                    app.visible_sections = ("esophagus", "stomach")
                _set_section_context(app, section, manual_text, base_text, finding_text)

                app.on_modules_changed(section)
                value_with_finding = getattr(app, f"txt_{section}").get("1.0", "end")
                self.assertIn(manual_text, value_with_finding)
                self.assertIn(finding_text.rstrip("."), value_with_finding)

                app.modules_vars[section]["M1"].set(False)
                app.on_modules_changed(section)
                value_after_uncheck = getattr(app, f"txt_{section}").get("1.0", "end")
                self.assertEqual(value_after_uncheck, manual_text)


if __name__ == "__main__":
    unittest.main()

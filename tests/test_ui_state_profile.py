import unittest
from types import SimpleNamespace
from unittest import mock

from endohelper.ui.app_state import AppStateMixin


class _DummyState(AppStateMixin):
    def __init__(self, spec):
        self._spec = spec

    def _get_active_profile_spec(self):
        return self._spec

    def _get_section_placeholders(self):
        return dict(self._spec.section_placeholders)


class TestUiStateProfile(unittest.TestCase):
    def test_get_visible_sections_uses_profile_spec(self):
        app = _DummyState(
            SimpleNamespace(
                visible_sections=("esophagus", "stomach"),
                section_placeholders={},
                mode_kind="endoscopy",
            )
        )
        self.assertEqual(app._get_visible_sections(), ("esophagus", "stomach"))
        self.assertTrue(app._is_section_visible("esophagus"))
        self.assertFalse(app._is_section_visible("duodenum"))

    def test_get_visible_sections_is_empty_for_operation_mode(self):
        app = _DummyState(
            SimpleNamespace(
                visible_sections=(),
                section_placeholders={},
                mode_kind="operation",
            )
        )
        self.assertEqual(app._get_mode_kind(), "operation")
        self.assertEqual(app._get_visible_sections(), ())

    def test_expand_protocol_texts_for_profile_supports_multiple_aliases(self):
        app = _DummyState(
            SimpleNamespace(
                visible_sections=("esophagus", "stomach"),
                section_placeholders={
                    "esophagus": "TracheaText",
                    "stomach": ("BronchiText", "MainBronchiText", "SegmentalBronchiText"),
                    "duodenum": (),
                },
                mode_kind="endoscopy",
            )
        )
        expanded = app._expand_protocol_texts_for_profile(
            {
                "EsophagusText": "TE",
                "StomachText": "BR",
                "DuodenumText": "",
                "ConclusionText": "OK",
            }
        )
        self.assertEqual(expanded["TracheaText"], "TE")
        self.assertEqual(expanded["BronchiText"], "BR")
        self.assertEqual(expanded["MainBronchiText"], "BR")
        self.assertEqual(expanded["SegmentalBronchiText"], "BR")

    def test_apply_window_geometry_sets_geometry_when_present(self):
        app = _DummyState(SimpleNamespace(visible_sections=(), section_placeholders={}, mode_kind="endoscopy"))
        calls = []
        app.geometry = lambda value: calls.append(value)

        app._apply_window_geometry("1024x700+15+20")
        app._apply_window_geometry(" ")

        self.assertEqual(calls, ["1024x700+15+20"])

    def test_apply_window_geometry_clamps_offscreen_values(self):
        app = _DummyState(SimpleNamespace(visible_sections=(), section_placeholders={}, mode_kind="endoscopy"))
        calls = []
        app.geometry = lambda value: calls.append(value)
        app.winfo_screenwidth = lambda: 1280
        app.winfo_screenheight = lambda: 1024

        app._apply_window_geometry("2200x1400+5000+9000")

        self.assertEqual(calls, ["1280x1024+0+0"])

    def test_apply_window_geometry_ignores_invalid_format(self):
        app = _DummyState(SimpleNamespace(visible_sections=(), section_placeholders={}, mode_kind="endoscopy"))
        calls = []
        app.geometry = lambda value: calls.append(value)

        app._apply_window_geometry("invalid-value")

        self.assertEqual(calls, [])

    def test_switch_profile_applies_settings_and_refreshes_runtime(self):
        class _Var:
            def __init__(self, value=""):
                self._value = value

            def set(self, value):
                self._value = value

            def get(self):
                return self._value

        class _DummySwitchState(AppStateMixin):
            def __init__(self):
                self.active_profile_id = "gastroscopy"
                self.profile_var = _Var("gastroscopy")
                self.selected_modules = {key: ["x"] for key in ("esophagus", "stomach", "duodenum")}
                self.insert_modules_applied = {key: ["x"] for key in ("esophagus", "stomach", "duodenum")}
                self.module_params = {key: {"a": 1} for key in ("esophagus", "stomach", "duodenum")}
                self.module_param_vars = {key: {"a": 1} for key in ("esophagus", "stomach", "duodenum")}
                self.module_param_entries = {key: {"a": 1} for key in ("esophagus", "stomach", "duodenum")}
                self.modules_vars = {key: {"a": 1} for key in ("esophagus", "stomach", "duodenum")}
                self._section_text_cache = {"x": 1}
                self._module_param_traces = {"x": 1}
                self._manual_section_overrides = {key: True for key in ("esophagus", "stomach", "duodenum")}
                self._manual_section_auto_findings = {key: ["x"] for key in ("esophagus", "stomach", "duodenum")}
                self._manual_section_auto_suffix = {key: "x" for key in ("esophagus", "stomach", "duodenum")}
                self._manual_conclusion_auto_findings = ["x"]
                self._manual_conclusion_auto_suffix = "x"
                self._manual_conclusion_override = True
                self.last_saved_file = object()
                self._replacements_cache_value = object()
                self._replacements_cache_fingerprint = object()
                self._study_lookup_last_key = "k"
                self._study_no_suggestions_cache_key = "k"
                self._study_no_suggestions_all = ("a",)
                self.operation_protocol_no_var = _Var("1")
                self.operation_base_var = _Var("b")
                self.operation_start_time_var = _Var("10:00")
                self.operation_end_time_var = _Var("11:00")
                self.operation_anesthesiologist_var = _Var("dr")
                self.operation_assistant_var = _Var("as")
                self._operation_bases_payload = object()
                self._operation_bases_by_title = {"x": 1}
                self._operation_description_base_title = "title"
                self.saved = 0
                self.cancelled = 0
                self.loaded_settings = []
                self.applied_settings = []
                self.window_titles = 0
                self.loaded_variants = 0
                self.refreshed = 0
                self.base_visibility = 0
                self.ok_logs = []

            def _profile_state_path(self):
                return "profile-state.json"

            def _load_profile_settings(self, profile_id):
                self.loaded_settings.append(profile_id)
                return {"sheet_name": profile_id}

            def _apply_profile_settings(self, settings):
                self.applied_settings.append(dict(settings))

            def _apply_profile_window_title(self):
                self.window_titles += 1

            def load_text_variants(self):
                self.loaded_variants += 1

            def refresh_profile_ui(self):
                self.refreshed += 1

            def apply_base_visibility(self):
                self.base_visibility += 1

            def _get_active_profile_button_label(self):
                return "Колоноскопия"

            def _cancel_pending_settings_save(self):
                self.cancelled += 1

            def save_settings(self):
                self.saved += 1

            def log_ok(self, message):
                self.ok_logs.append(str(message))

        app = _DummySwitchState()
        with mock.patch("endohelper.ui.app_state.save_active_profile") as save_profile_mock:
            app.switch_profile("colonoscopy")

        self.assertEqual(app.active_profile_id, "colonoscopy")
        self.assertEqual(app.profile_var.get(), "colonoscopy")
        self.assertEqual(app.loaded_settings, ["colonoscopy"])
        self.assertEqual(app.applied_settings, [{"sheet_name": "colonoscopy"}])
        self.assertEqual(app.cancelled, 1)
        self.assertEqual(app.saved, 1)
        self.assertEqual(app.window_titles, 1)
        self.assertEqual(app.loaded_variants, 1)
        self.assertEqual(app.refreshed, 1)
        self.assertEqual(app.base_visibility, 1)
        self.assertTrue(any("Колоноскопия" in message for message in app.ok_logs))
        self.assertEqual(app.selected_modules, {key: [] for key in ("esophagus", "stomach", "duodenum")})
        self.assertEqual(app.operation_protocol_no_var.get(), "")
        save_profile_mock.assert_called_once_with("colonoscopy", "profile-state.json")

    def test_init_state_populates_profile_vars_and_runtime_defaults(self):
        class _Var:
            def __init__(self, value=None):
                self._value = value

            def set(self, value):
                self._value = value

            def get(self):
                return self._value

        class _FakeTk:
            StringVar = _Var
            BooleanVar = _Var

        fake_module = SimpleNamespace(
            tk=_FakeTk,
            COLUMN_DEFAULTS={"study_no": "№"},
            load_active_profile=lambda _path: "colonoscopy",
            normalize_profile_id=lambda value: str(value or "").strip().lower() or "gastroscopy",
            is_enabled=lambda _name: True,
            sanitize_priority_map=lambda value: {"x": 1} if value else {},
            normalize_hotkeys_map=lambda value: {"save": "<Control-s>"} if value else {},
        )

        class _DummyInitState(AppStateMixin):
            @staticmethod
            def _app_state_module():
                return fake_module

            def _profile_state_path(self):
                return "profile-state.json"

            def _load_profile_settings(self, profile_id):
                self.loaded_profile_id = profile_id
                return {
                    "excel_path": "excel.xlsx",
                    "template_path": "template.docx",
                    "consent_template_path": "consent.docx",
                    "default_save_dir": "D:/save",
                    "last_study_no": "42",
                    "ignore_empty": True,
                    "auto_conclusion": False,
                    "conclusion_dragdrop_enabled": True,
                    "shorten_fio_in_logs": True,
                    "show_base": False,
                    "sheet_name": "Sheet1",
                    "use_active_sheet": False,
                    "column_mapping": {"fio": "Пациент"},
                    "column_start_cells": {"study_no": "B2"},
                    "conclusion_item_priority": {"x": 1},
                    "hotkeys_map": {"save": "<Control-s>"},
                    "window_geometry": "900x700+5+10",
                }

            def _resolve_texts_dir_for_profile(self, settings, profile_id):
                self.resolved_texts_dir = (dict(settings), profile_id)
                return "D:/texts"

            def _apply_window_geometry(self, value):
                self.geometry_applied = value

            def _apply_profile_window_title(self):
                self.window_title_applied = True

        app = _DummyInitState()
        app.init_state()

        self.assertEqual(app.active_profile_id, "colonoscopy")
        self.assertEqual(app.profile_var.get(), "colonoscopy")
        self.assertEqual(app.loaded_profile_id, "colonoscopy")
        self.assertEqual(app.excel_path_var.get(), "excel.xlsx")
        self.assertEqual(app.template_path_var.get(), "template.docx")
        self.assertEqual(app.consent_template_path_var.get(), "consent.docx")
        self.assertEqual(app.texts_dir_var.get(), "D:/texts")
        self.assertEqual(app.study_no_var.get(), "")
        self.assertTrue(app.ignore_empty_var.get())
        self.assertFalse(app.auto_conclusion_var.get())
        self.assertEqual(app.sheet_name_var.get(), "Sheet1")
        self.assertFalse(app.use_active_sheet_var.get())
        self.assertEqual(app.column_mapping["study_no"], "№")
        self.assertEqual(app.column_mapping["fio"], "Пациент")
        self.assertEqual(app.column_start_cells, {"study_no": "B2"})
        self.assertEqual(app.selected_modules, {key: [] for key in ("esophagus", "stomach", "duodenum")})
        self.assertEqual(app.modules_vars, {key: {} for key in ("esophagus", "stomach", "duodenum")})
        self.assertEqual(app.last_saved_path, "")
        self.assertIsNone(app.last_saved_file)
        self.assertEqual(app.geometry_applied, "900x700+5+10")
        self.assertTrue(app.window_title_applied)

    def test_init_state_migrates_legacy_operation_table_into_first_source(self):
        class _Var:
            def __init__(self, value=None):
                self._value = value

            def set(self, value):
                self._value = value

            def get(self):
                return self._value

        class _FakeTk:
            StringVar = _Var
            BooleanVar = _Var

        fake_module = SimpleNamespace(
            tk=_FakeTk,
            COLUMN_DEFAULTS={"study_no": "№"},
            load_active_profile=lambda _path: "operation",
            normalize_profile_id=lambda value: str(value or "").strip().lower() or "gastroscopy",
            is_enabled=lambda _name: True,
            sanitize_priority_map=lambda value: dict(value or {}),
            normalize_hotkeys_map=lambda value: dict(value or {}),
        )

        class _DummyInitState(AppStateMixin):
            @staticmethod
            def _app_state_module():
                return fake_module

            def _profile_state_path(self):
                return "profile-state.json"

            def _load_profile_settings(self, profile_id):
                self.loaded_profile_id = profile_id
                return {
                    "excel_path": "legacy.xlsx",
                    "template_path": "template.docx",
                    "consent_template_path": "",
                    "texts_dir": "D:/texts",
                    "default_save_dir": "",
                    "sheet_name": "LegacySheet",
                    "use_active_sheet": False,
                    "column_mapping": {"fio": "Пациент"},
                    "column_start_cells": {"study_no": "B2"},
                    "operation_table_sources": [],
                    "operation_default_table_source_id": "",
                }

            def _resolve_texts_dir_for_profile(self, settings, profile_id):
                return "D:/texts"

            def _apply_window_geometry(self, value):
                self.geometry_applied = value

            def _apply_profile_window_title(self):
                self.window_title_applied = True

        app = _DummyInitState()
        app.init_state()

        self.assertEqual(app.active_profile_id, "operation")
        self.assertEqual(
            app.operation_table_sources,
            [
                {
                    "id": "source_1",
                    "title": "Файл 1",
                    "excel_path": "legacy.xlsx",
                    "sheet_name": "LegacySheet",
                    "use_active_sheet": False,
                    "column_mapping": {"fio": "Пациент"},
                    "column_start_cells": {"study_no": "B2"},
                }
            ],
        )
        self.assertEqual(app.operation_default_table_source_id, "source_1")
        self.assertEqual(app.excel_path_var.get(), "")

        # Старые настройки колонок не должны восстанавливать источник после сброса.
        app._init_sheet_state(fake_module, {"column_mapping": {"study_no": "№"}})
        self.assertEqual(app.operation_table_sources, [])

    def test_resolve_texts_dir_for_profile_prefers_existing_configured_dir(self):
        class _DummyStorageState(AppStateMixin):
            @staticmethod
            def _app_state_module():
                class _FakeOsPath:
                    @staticmethod
                    def isdir(path):
                        return path == "D:/configured"

                return SimpleNamespace(os=SimpleNamespace(path=_FakeOsPath))

            def _ensure_profile_texts_dir(self, profile_id):
                raise AssertionError(f"fallback should not be used: {profile_id}")

        app = _DummyStorageState()
        resolved = app._resolve_texts_dir_for_profile({"texts_dir": "D:/configured"}, "gastroscopy")
        self.assertEqual(resolved, "D:/configured")


if __name__ == "__main__":
    unittest.main()

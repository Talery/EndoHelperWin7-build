import unittest
from types import SimpleNamespace
from unittest import mock

from endohelper.ui.protocol_editor import ProtocolEditorWindow
from endohelper.ui.editors.templates_tab import TemplatesTab


class _ModulesTabStub:
    def __init__(self, section: str):
        self._section = section
        self.captured_vars = None

    def get_selected_section(self):
        return self._section

    def set_available_vars(self, vars_list):
        self.captured_vars = list(vars_list or [])


class _DefaultsTabStub:
    def __init__(self):
        self.captured = None

    def set_available_vars(self, data):
        self.captured = dict(data or {})


class _TemplatesTabStub:
    def __init__(self, text_by_file):
        self._text_by_file = dict(text_by_file or {})

    def get_raw_file_text(self, filename: str):
        return self._text_by_file.get(filename, "")


class TestProtocolEditorVarHints(unittest.TestCase):
    def test_sync_module_placeholder_hints_uses_current_section(self):
        modules = _ModulesTabStub("stomach")
        editor = SimpleNamespace(
            modules_tab=modules,
            _vars_by_section={
                "esophagus": ["E_FIELD"],
                "stomach": ["S_FIELD"],
            },
        )

        ProtocolEditorWindow._sync_module_placeholder_hints(editor)

        self.assertEqual(modules.captured_vars, ["S_FIELD"])

    def test_refresh_variable_hints_routes_vars_to_selected_module_section(self):
        modules = _ModulesTabStub("stomach")
        defaults = _DefaultsTabStub()
        templates = _TemplatesTabStub(
            {
                "esophagus.txt": "Норма - {[E_FIELD]}",
                "stomach.txt": "Норма - {[S_FIELD]}",
                "duodenum.txt": "Норма - {[D_FIELD]}",
            }
        )
        statuses = []
        refresh_calls = []

        editor = SimpleNamespace(
            get_template_files=lambda: ["esophagus.txt", "stomach.txt", "duodenum.txt"],
            templates_tab=templates,
            section_template_files={
                "esophagus": "esophagus.txt",
                "stomach": "stomach.txt",
                "duodenum": "duodenum.txt",
            },
            modules_tab=modules,
            defaults_tab=defaults,
            _vars_by_section={},
            _set_status=lambda msg, ok=True: statuses.append((msg, ok)),
            schedule_preview_refresh=lambda: refresh_calls.append(True),
        )
        editor._sync_module_placeholder_hints = lambda: ProtocolEditorWindow._sync_module_placeholder_hints(editor)

        ProtocolEditorWindow.refresh_variable_hints(editor)

        self.assertEqual(modules.captured_vars, ["S_FIELD"])
        self.assertIn("D_FIELD", defaults.captured.get("duodenum", []))
        self.assertTrue(statuses)
        self.assertTrue(refresh_calls)

    def test_refresh_variable_hints_is_skipped_when_tabs_are_absent(self):
        statuses = []
        editor = SimpleNamespace(
            templates_tab=None,
            defaults_tab=None,
            _vars_by_section={"esophagus": ["X"]},
            _set_status=lambda msg, ok=True: statuses.append((msg, ok)),
        )

        ProtocolEditorWindow.refresh_variable_hints(editor)

        self.assertEqual(editor._vars_by_section, {})
        self.assertTrue(statuses)
        self.assertTrue(statuses[0][1])

    def test_resolve_profile_items_uses_master_profiles(self):
        master = SimpleNamespace(
            _iter_profiles=lambda: [
                SimpleNamespace(profile_id="gastroscopy", button_label="Гастроскопия"),
                SimpleNamespace(profile_id="colonoscopy", button_label="Колоноскопия"),
            ]
        )
        editor = SimpleNamespace()

        items = ProtocolEditorWindow._resolve_profile_items(editor, master)

        self.assertEqual(
            items,
            [("Гастроскопия", "gastroscopy"), ("Колоноскопия", "colonoscopy")],
        )

    def test_switch_profile_from_editor_reopens_window(self):
        switched_to = []
        logs = []
        statuses = []
        destroyed = {"value": False}

        class _Var:
            def __init__(self, value):
                self._value = value

            def get(self):
                return self._value

        master = SimpleNamespace(
            active_profile_id="gastroscopy",
            hotkeys_map={"open_editor": "<Control-e>"},
            texts_dir_var=_Var(r"D:\protocol_texts_colonoscopy"),
            switch_profile=lambda profile_id: switched_to.append(profile_id),
        )

        editor = SimpleNamespace(
            master=master,
            on_saved=object(),
            log=SimpleNamespace(log_info=lambda msg: logs.append(msg)),
            _set_status=lambda msg, ok=True: statuses.append((msg, ok)),
            _sync_profile_selector_from_master=lambda _master: None,
            _resolve_editor_texts_dir=lambda _master: r"D:\protocol_texts_colonoscopy",
            geometry=lambda: "980x760",
            destroy=lambda: destroyed.__setitem__("value", True),
        )

        created = []

        class _NewWindow:
            def geometry(self, value):
                created.append(("geometry", value))

        with mock.patch("endohelper.ui.protocol_editor.ProtocolEditorWindow", side_effect=lambda *a, **k: _NewWindow()) as cls_mock:
            result = ProtocolEditorWindow._switch_profile_from_editor(editor, "colonoscopy")

        self.assertTrue(result)
        self.assertEqual(switched_to, ["colonoscopy"])
        self.assertTrue(destroyed["value"])
        self.assertTrue(any("[FIX] Переключение профиля из редактора" in msg for msg in logs))
        self.assertTrue(any(item == ("geometry", "980x760") for item in created))
        self.assertEqual(cls_mock.call_count, 1)
        args, kwargs = cls_mock.call_args
        self.assertEqual(args[0], master)
        self.assertEqual(kwargs["texts_dir"], r"D:\protocol_texts_colonoscopy")
        self.assertEqual(kwargs["hotkeys_map"], {"open_editor": "<Control-e>"})
        self.assertFalse(statuses)

    def test_resolve_mode_kind_from_master(self):
        master = SimpleNamespace(_get_mode_kind=lambda: "operation")
        editor = SimpleNamespace()

        mode = ProtocolEditorWindow._resolve_mode_kind(editor, master)

        self.assertEqual(mode, "operation")

    def test_templates_tab_base_defaults_normalization(self):
        tab = SimpleNamespace()
        normalized = TemplatesTab._normalize_base_defaults(
            tab,
            {"__base_default__": {"esophagus": "Норма", "stomach": "Вариант 1", "duodenum": ""}},
        )
        self.assertEqual(
            normalized,
            {"esophagus": "Норма", "stomach": "Вариант 1"},
        )

    def test_templates_tab_rename_base_default_variant(self):
        tab = SimpleNamespace(base_defaults_by_section={"stomach": "Старый"})

        TemplatesTab._rename_base_default_variant(tab, "stomach", "Старый", "Новый")

        self.assertEqual(tab.base_defaults_by_section["stomach"], "Новый")

    def test_templates_tab_drop_base_default_variant_uses_fallback(self):
        tab = SimpleNamespace(
            base_defaults_by_section={"stomach": "Пользовательский"},
            tpl_items_order=["Норма", "Пользовательский", "Вариант B"],
        )
        tab._fallback_default_key = lambda _section: TemplatesTab._fallback_default_key(tab, _section)

        TemplatesTab._drop_base_default_variant(tab, "stomach", "Пользовательский")

        self.assertEqual(tab.base_defaults_by_section["stomach"], "Норма")


if __name__ == "__main__":
    unittest.main()

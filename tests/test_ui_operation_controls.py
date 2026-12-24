import unittest
from types import SimpleNamespace

from endohelper.ui.app_ui_controls import AppUIControlsMixin
from endohelper.ui.app_ui_protocol_panel import AppUIProtocolPanelMixin


class TestUiOperationControls(unittest.TestCase):
    def test_conclusion_keyrelease_handler_switches_mode_dynamically(self):
        calls = []
        mode = {"value": "operation"}
        app = SimpleNamespace(
            _get_mode_kind=lambda: mode["value"],
            on_text_edited=lambda **kwargs: calls.append(kwargs),
        )
        app._is_operation_mode_active_for_conclusion = (
            lambda: AppUIProtocolPanelMixin._is_operation_mode_active_for_conclusion(app)
        )

        AppUIProtocolPanelMixin._on_conclusion_text_edited(app)
        mode["value"] = "gastroscopy"
        AppUIProtocolPanelMixin._on_conclusion_text_edited(app)

        self.assertEqual(calls[0], {"section": "stomach"})
        self.assertEqual(calls[1], {"is_conclusion": True})

    def test_refresh_operation_mode_ui_toggles_text_height_and_dragdrop_hint(self):
        class _Text:
            def __init__(self):
                self.heights = []

            def configure(self, **kwargs):
                self.heights.append(kwargs.get("height"))

        class _Hint:
            def __init__(self, visible=True):
                self.visible = bool(visible)
                self.pack_calls = 0
                self.forget_calls = 0

            def winfo_manager(self):
                return "pack" if self.visible else ""

            def pack_forget(self):
                self.visible = False
                self.forget_calls += 1

            def pack(self, **_kwargs):
                self.visible = True
                self.pack_calls += 1

        txt = _Text()
        hint = _Hint(visible=True)
        app = SimpleNamespace(
            _is_operation_mode_active=lambda: True,
            refresh_operation_bases=lambda: None,
            _sync_operation_description_from_selected_base=lambda force=False: None,
            txt_conclusion=txt,
            conclusion_dragdrop_hint_label=hint,
        )

        AppUIControlsMixin.refresh_operation_mode_ui(app)
        self.assertEqual(txt.heights[-1], 18)
        self.assertFalse(hint.visible)

        app._is_operation_mode_active = lambda: False
        AppUIControlsMixin.refresh_operation_mode_ui(app)
        self.assertEqual(txt.heights[-1], 3)
        self.assertTrue(hint.visible)

    def test_refresh_operation_mode_ui_rebinds_dragdrop_for_non_operation(self):
        calls = []
        app = SimpleNamespace(
            _is_operation_mode_active=lambda: False,
            bind_conclusion_dragdrop=lambda: calls.append("bind"),
        )

        AppUIControlsMixin.refresh_operation_mode_ui(app)

        self.assertEqual(calls, ["bind"])

    def test_refresh_operation_mode_ui_toggles_consent_button_by_profile(self):
        class _Button:
            def __init__(self, visible=False):
                self.visible = bool(visible)
                self.pack_calls = 0
                self.forget_calls = 0

            def winfo_manager(self):
                return "pack" if self.visible else ""

            def pack(self, **_kwargs):
                self.visible = True
                self.pack_calls += 1

            def pack_forget(self):
                self.visible = False
                self.forget_calls += 1

        button = _Button(visible=False)
        app = SimpleNamespace(
            _is_operation_mode_active=lambda: False,
            _supports_consent_generation=lambda: True,
            btn_consent=button,
            bind_conclusion_dragdrop=lambda: None,
        )

        AppUIControlsMixin.refresh_operation_mode_ui(app)
        self.assertTrue(button.visible)

        app._supports_consent_generation = lambda: False
        AppUIControlsMixin.refresh_operation_mode_ui(app)
        self.assertFalse(button.visible)

    def test_refresh_operation_mode_ui_disables_refresh_conclusion_button_in_operation_mode(self):
        class _Button:
            def __init__(self):
                self.states = []

            def configure(self, **kwargs):
                self.states.append(kwargs.get("state"))

        button = _Button()
        app = SimpleNamespace(
            _is_operation_mode_active=lambda: True,
            refresh_operation_bases=lambda: None,
            _sync_operation_description_from_selected_base=lambda force=False: None,
            btn_refresh_conclusion=button,
        )

        AppUIControlsMixin.refresh_operation_mode_ui(app)
        self.assertEqual(button.states[-1], "disabled")

        app._is_operation_mode_active = lambda: False
        AppUIControlsMixin.refresh_operation_mode_ui(app)
        self.assertEqual(button.states[-1], "normal")

    def test_normalize_operation_time_input_adds_colon_for_4_digits(self):
        value = AppUIControlsMixin._normalize_operation_time_input("1230")
        self.assertEqual(value, "12:30")

    def test_autoformat_operation_time_var_updates_value(self):
        class _Var:
            def __init__(self, value):
                self._value = value

            def get(self):
                return self._value

            def set(self, value):
                self._value = value

        cursor_calls = []
        app = SimpleNamespace(
            operation_start_time_var=_Var("1230"),
            _operation_time_autofmt_guard=False,
        )
        widget = SimpleNamespace(icursor=lambda pos: cursor_calls.append(pos))

        AppUIControlsMixin._autoformat_operation_time_var(
            app,
            "operation_start_time_var",
            widget=widget,
        )

        self.assertEqual(app.operation_start_time_var.get(), "12:30")
        self.assertEqual(cursor_calls, ["end"])

    def test_sync_operation_description_updates_when_base_changes(self):
        state = {"text": "Old text", "course": "Old course"}
        app = SimpleNamespace(
            operation_base_var=SimpleNamespace(get=lambda: "Base 2"),
            _operation_description_base_title="Base 1",
            _is_operation_mode_active=lambda: True,
            get_selected_operation_base=lambda: {
                "title": "Base 2",
                "operation_description": "Description from base 2",
                "operation_course": "Course from base 2",
            },
            _get_operation_text_editor_value=lambda: state["text"],
            _set_operation_text_editor_value=lambda value: state.__setitem__("text", str(value)),
            _get_operation_course_editor_value=lambda: state["course"],
            _set_operation_course_editor_value=lambda value: state.__setitem__("course", str(value)),
        )

        AppUIControlsMixin._sync_operation_description_from_selected_base(app, force=False)

        self.assertEqual(state["text"], "Description from base 2")
        self.assertEqual(state["course"], "Course from base 2")
        self.assertEqual(app._operation_description_base_title, "Base 2")

    def test_sync_operation_description_keeps_manual_text_when_base_same(self):
        state = {"text": "Manual text", "course": "Manual course"}
        app = SimpleNamespace(
            operation_base_var=SimpleNamespace(get=lambda: "Base 1"),
            _operation_description_base_title="Base 1",
            _is_operation_mode_active=lambda: True,
            get_selected_operation_base=lambda: {
                "title": "Base 1",
                "operation_description": "Description from base 1",
                "operation_course": "Course from base 1",
            },
            _get_operation_text_editor_value=lambda: state["text"],
            _set_operation_text_editor_value=lambda value: state.__setitem__("text", str(value)),
            _get_operation_course_editor_value=lambda: state["course"],
            _set_operation_course_editor_value=lambda value: state.__setitem__("course", str(value)),
        )

        AppUIControlsMixin._sync_operation_description_from_selected_base(app, force=False)

        self.assertEqual(state["text"], "Manual text")
        self.assertEqual(state["course"], "Manual course")
        self.assertEqual(app._operation_description_base_title, "Base 1")


if __name__ == "__main__":
    unittest.main()

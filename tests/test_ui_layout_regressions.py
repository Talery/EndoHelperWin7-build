import unittest

from endohelper.ui.editors.base import EditorBaseWindow
from endohelper.ui.editors.modules_tab import ModulesTab
from endohelper.ui.editors.templates_tab import TemplatesTab
from endohelper.ui.app_ui import AppUIMixin
from endohelper.ui.app_ui_profiles_refresh import AppUIProfilesRefreshMixin
from endohelper.ui.app_ui_profiles_sections import AppUIProfilesSectionsMixin


class _FakeSection:
    def __init__(self):
        self.closed = 0
        self.opened = 0

    def close(self):
        self.closed += 1

    def open(self):
        self.opened += 1


class _FakeCanvas:
    def __init__(self):
        self.moves = []

    def yview_moveto(self, value):
        self.moves.append(float(value))


class _FakeScroll:
    def __init__(self):
        self.canvas = _FakeCanvas()
        self.hint_refresh_calls = 0

    def _refresh_scroll_hints(self):
        self.hint_refresh_calls += 1


class _FakeBoolVar:
    def __init__(self, value=False):
        self._value = bool(value)

    def get(self):
        return self._value


class _FakePackWidget:
    def __init__(self, *, visible=True):
        self._visible = bool(visible)
        self.pack_calls = []
        self.forget_calls = 0
        self._pack_before = None

    def winfo_manager(self):
        return "pack" if self._visible else ""

    def pack(self, **kwargs):
        before = kwargs.get("before")
        if before is not None and hasattr(before, "winfo_manager") and not bool(before.winfo_manager()):
            raise RuntimeError("before target is not packed")
        self._visible = True
        self.pack_calls.append(dict(kwargs))

    def pack_forget(self):
        self._visible = False
        self.forget_calls += 1


class _DummyUi(AppUIMixin):
    def __init__(self):
        self.sec_esophagus = _FakeSection()
        self.sec_stomach = _FakeSection()
        self.sec_duodenum = _FakeSection()
        self.sec_conclusion = _FakeSection()
        self.scroll = _FakeScroll()
        self.update_calls = 0
        self.logs = []

    def update_idletasks(self):
        self.update_calls += 1

    def log_info(self, message):
        self.logs.append(str(message))


class _DummySections(AppUIProfilesSectionsMixin):
    def __init__(self):
        self.sec_esophagus = _FakePackWidget(visible=True)
        self.sec_stomach = _FakePackWidget(visible=True)
        self.sec_duodenum = _FakePackWidget(visible=True)
        self.sec_conclusion = _FakePackWidget(visible=True)


class _DummyVar:
    def __init__(self, value=""):
        self._value = value

    def get(self):
        return self._value


class _DummyProfilesRefresh(AppUIProfilesRefreshMixin):
    def __init__(self):
        self.profile_var = _DummyVar("operation")
        self._profile_buttons = {}
        self.protocol_title_label = None
        self.sec_esophagus = _FakePackWidget(visible=True)
        self.sec_stomach = _FakePackWidget(visible=True)
        self.sec_duodenum = _FakePackWidget(visible=True)
        self.sec_conclusion = _FakePackWidget(visible=True)
        self.protocol_header_host = _FakePackWidget(visible=True)
        self.workspace_pane = _FakePackWidget(visible=False)
        self.run_panel_host = _FakePackWidget(visible=True)
        self.operation_ui_refresh_calls = 0
        self.base_menu_refresh_calls = 0
        self.last_visible_sections = None

    def _get_mode_kind(self):
        return "operation"

    def _get_visible_sections(self):
        return ()

    def _get_section_titles(self):
        return {}

    def _apply_protocol_section_visibility(self, _sections):
        self.last_visible_sections = tuple(_sections)

    def refresh_operation_mode_ui(self):
        self.operation_ui_refresh_calls += 1

    def refresh_base_section_menu(self):
        self.base_menu_refresh_calls += 1


class TestUiLayoutRegressions(unittest.TestCase):
    def test_collapse_protocol_sections_resets_scroll_to_top(self):
        app = _DummyUi()

        app.collapse_protocol_sections()

        self.assertEqual(app.sec_esophagus.closed, 1)
        self.assertEqual(app.sec_stomach.closed, 1)
        self.assertEqual(app.sec_duodenum.closed, 1)
        self.assertEqual(app.sec_conclusion.closed, 1)
        self.assertEqual(app.scroll.canvas.moves, [0.0])
        self.assertEqual(app.scroll.hint_refresh_calls, 1)
        self.assertGreaterEqual(app.update_calls, 1)
        self.assertTrue(any("[FIX]" in item for item in app.logs))

    def test_modules_tab_value_text_min_size_is_non_zero(self):
        self.assertGreaterEqual(ModulesTab.VALUE_TEXT_MIN_WIDTH, 240)
        self.assertGreaterEqual(ModulesTab.VALUE_TEXT_MIN_HEIGHT, 100)

    def test_templates_tab_text_min_size_is_non_zero(self):
        self.assertGreaterEqual(TemplatesTab.BODY_TEXT_MIN_WIDTH, 280)
        self.assertGreaterEqual(TemplatesTab.BODY_TEXT_MIN_HEIGHT, 120)

    def test_editor_workspace_panes_have_min_heights(self):
        self.assertGreaterEqual(EditorBaseWindow.EDITOR_PANE_MIN_HEIGHT, 320)
        self.assertGreaterEqual(EditorBaseWindow.PREVIEW_PANE_MIN_HEIGHT, 120)
        self.assertGreaterEqual(
            EditorBaseWindow.PREVIEW_PANE_DEFAULT_HEIGHT,
            EditorBaseWindow.PREVIEW_PANE_MIN_HEIGHT,
        )

    def test_live_preview_is_temporarily_disabled(self):
        self.assertFalse(EditorBaseWindow.LIVE_PREVIEW_ENABLED)

    def test_main_window_protocol_log_splitter_has_sane_min_sizes(self):
        self.assertGreaterEqual(AppUIMixin.PROTOCOL_LOG_TOP_MIN_HEIGHT, 240)
        self.assertGreaterEqual(AppUIMixin.PROTOCOL_LOG_BOTTOM_MIN_HEIGHT, 100)
        self.assertGreaterEqual(
            AppUIMixin.PROTOCOL_LOG_BOTTOM_DEFAULT_HEIGHT,
            AppUIMixin.PROTOCOL_LOG_BOTTOM_MIN_HEIGHT,
        )

    def test_apply_base_visibility_repack_works_when_modules_block_hidden(self):
        app = _DummyUi()
        hidden_modules_block = _FakePackWidget(visible=False)
        visible_text_label = _FakePackWidget(visible=True)
        base_row = _FakePackWidget(visible=False)
        base_row._pack_before_primary = hidden_modules_block
        base_row._pack_before_fallback = visible_text_label

        app._base_rows_by_section = {"esophagus": base_row}
        app.show_base_esophagus_var = _FakeBoolVar(True)
        app.show_base_stomach_var = _FakeBoolVar(True)
        app.show_base_duodenum_var = _FakeBoolVar(True)

        app.apply_base_visibility()

        self.assertEqual(base_row.winfo_manager(), "pack")
        self.assertEqual(len(base_row.pack_calls), 1)
        self.assertIs(base_row.pack_calls[0].get("before"), visible_text_label)

    def test_apply_protocol_section_visibility_hides_all_for_empty_visible_sections(self):
        app = _DummySections()

        app._apply_protocol_section_visibility(())

        self.assertEqual(app.sec_esophagus.winfo_manager(), "")
        self.assertEqual(app.sec_stomach.winfo_manager(), "")
        self.assertEqual(app.sec_duodenum.winfo_manager(), "")

    def test_operation_mode_keeps_workspace_for_text_and_log(self):
        app = _DummyProfilesRefresh()

        app.refresh_profile_ui()

        self.assertEqual(app.last_visible_sections, ())
        self.assertEqual(app.protocol_header_host.winfo_manager(), "")
        self.assertEqual(app.workspace_pane.winfo_manager(), "pack")
        self.assertEqual(app.operation_ui_refresh_calls, 1)
        self.assertEqual(app.base_menu_refresh_calls, 1)


if __name__ == "__main__":
    unittest.main()

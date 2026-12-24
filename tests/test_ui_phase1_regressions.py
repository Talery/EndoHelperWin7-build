import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from endohelper.ui.actions_controller import ActionsController
from endohelper.ui.app_actions import AppActionsMixin, PreparedPayload
from endohelper.ui.app_menu import AppMenuMixin


class _Var:
    def __init__(self, value=""):
        self._value = value
        self._callbacks = []

    def get(self):
        return self._value

    def set(self, value):
        self._value = value
        for cb in list(self._callbacks):
            try:
                cb()
            except Exception:
                pass

    def trace_add(self, _mode, callback):
        self._callbacks.append(callback)
        return str(len(self._callbacks))

    def trace_remove(self, _mode, token):
        try:
            idx = int(str(token)) - 1
        except Exception:
            return
        if 0 <= idx < len(self._callbacks):
            self._callbacks[idx] = lambda: None


class _DummyActions(AppActionsMixin):
    def __init__(self):
        self.excel_path_var = _Var("")
        self.template_path_var = _Var("")
        self.consent_template_path_var = _Var("")
        self.study_no_var = _Var("")
        self.sheet_name_var = _Var("")
        self.use_active_sheet_var = _Var(False)
        self.ignore_empty_var = _Var(False)
        self.default_save_dir_var = _Var("")
        self.column_mapping = {}
        self.column_start_cells = {}
        self._errors = []
        self._infos = []
        self._oks = []
        self.focus_called = False

    def log_err(self, msg):
        self._errors.append(msg)

    def log_info(self, msg):
        self._infos.append(msg)

    def log_ok(self, msg):
        self._oks.append(msg)

    def focus_study_no(self):
        self.focus_called = True

    def collect_protocol_texts(self):
        return {}


class _DummyPreviewActions(_DummyActions):
    def __init__(self, template_path):
        super().__init__()
        self.template_path_var = _Var(template_path)

    def _prepare_payload(self, for_preview: bool):
        if not for_preview:
            return None
        return PreparedPayload(fields={"PatientName": "Test"}, default_filename="preview.docx")

    def _fill_and_save(self, fields: dict, out_path: str) -> bool:
        raise AssertionError("_fill_and_save should not be used in preview()")


class _DummyMenu(AppMenuMixin):
    def __init__(self):
        self.excel_path_var = _Var("")
        self.template_path_var = _Var("")
        self.consent_template_path_var = _Var("")
        self.texts_dir_var = _Var("")
        self.default_save_dir_var = _Var("")
        self.study_no_var = _Var("")
        self.ignore_empty_var = _Var(False)
        self.auto_conclusion_var = _Var(True)
        self.conclusion_dragdrop_enabled_var = _Var(True)
        self.shorten_fio_in_log_var = _Var(False)
        self.show_base_esophagus_var = _Var(False)
        self.show_base_stomach_var = _Var(False)
        self.show_base_duodenum_var = _Var(False)
        self.sheet_name_var = _Var("")
        self.use_active_sheet_var = _Var(False)
        self.conclusion_item_priority = {}
        self.column_mapping = {}
        self.column_start_cells = {}
        self.saved = False
        self._errors = []
        self._infos = []
        self._oks = []
        self.profile_var = _Var("gastroscopy")
        self.active_profile_id = "gastroscopy"
        self.loaded_text_variants = 0
        self.preserved_text_variants = 0

    def _resolve_study_table_context(self):
        return ActionsController(self)._resolve_study_table_context()

    def save_settings(self):
        self.saved = True

    def log_err(self, msg):
        self._errors.append(msg)

    def log_info(self, msg):
        self._infos.append(msg)

    def log_ok(self, msg):
        self._oks.append(msg)

    def load_text_variants(self):
        self.loaded_text_variants += 1

    def load_text_variants_preserving_texts(self):
        self.preserved_text_variants += 1


class _FakeWidget:
    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs

    def pack(self, *args, **kwargs):
        return None

    def configure(self, **kwargs):
        self.kwargs.update(kwargs)


class _FakeTopLevel(_FakeWidget):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.destroyed = False
        self._title = ""
        self._geometry = ""

    def title(self, value):
        self._title = value

    def geometry(self, value):
        self._geometry = value

    def transient(self, *_args, **_kwargs):
        return None

    def destroy(self):
        self.destroyed = True


class _FakeCombobox(_FakeWidget):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._value = ""
        self._state = kwargs.get("state")

    def set(self, value):
        self._value = value

    def get(self):
        return self._value

    def configure(self, **kwargs):
        super().configure(**kwargs)
        if "state" in kwargs:
            self._state = kwargs["state"]


class _FakeMenu:
    def __init__(self):
        self.items = []

    def delete(self, *_args, **_kwargs):
        self.items = []

    def add_checkbutton(self, **kwargs):
        self.items.append(dict(kwargs))


class _FakeImportPreviewWindow:
    called_args = None

    def __init__(self, *args, **_kwargs):
        _FakeImportPreviewWindow.called_args = args
        self._result = True

    def show_modal(self):
        return self._result


class _FakeReplacementsWindow:
    called_args = None
    called_kwargs = None

    def __init__(self, *args, **kwargs):
        _FakeReplacementsWindow.called_args = args
        _FakeReplacementsWindow.called_kwargs = kwargs


class _FakeSettingsHubWindow:
    called_args = None
    called_kwargs = None
    show_modal_called = False

    def __init__(self, *args, **kwargs):
        _FakeSettingsHubWindow.called_args = args
        _FakeSettingsHubWindow.called_kwargs = kwargs

    def show_modal(self):
        _FakeSettingsHubWindow.show_modal_called = True


class TestUiPhase1Regressions(unittest.TestCase):
    def test_validate_inputs_returns_tuple_without_recursion(self):
        app = _DummyActions()
        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            template_path = os.path.join(tmp, "tpl.docx")
            with open(excel_path, "wb") as f:
                f.write(b"x")
            with open(template_path, "wb") as f:
                f.write(b"x")

            app.excel_path_var.set(excel_path)
            app.template_path_var.set(template_path)
            app.study_no_var.set("123")

            result = app._validate_inputs()

        self.assertEqual(result, (excel_path, template_path, "123"))
        self.assertFalse(app.focus_called)

    def test_preview_uses_two_argument_engine_call(self):
        app = _DummyPreviewActions(template_path=r"C:\tmp\template.docx")

        with mock.patch("endohelper.word.engine_word.preview_template_word") as preview_mock:
            app.preview()

        preview_mock.assert_called_once_with(r"C:\tmp\template.docx", {"PatientName": "Test"})

    def test_save_settings_uses_profile_path_when_available(self):
        app = _DummyMenu()
        app._get_settings_path = lambda: r"D:\profiles\settings_colonoscopy.json"

        with mock.patch("endohelper.ui.app_menu.save_settings") as save_settings_mock:
            AppMenuMixin.save_settings(app)

        self.assertTrue(save_settings_mock.called)
        self.assertEqual(save_settings_mock.call_args.args[1], r"D:\profiles\settings_colonoscopy.json")

    def test_build_settings_payload_includes_current_window_geometry(self):
        app = _DummyMenu()
        app.geometry = lambda: "1200x780+25+35"

        payload = app._build_settings_payload()

        self.assertEqual(payload["window_geometry"], "1200x780+25+35")

    def test_save_settings_shows_temporary_saved_feedback_in_title(self):
        app = _DummyMenu()
        state = {"title": "EndoHelper - Гастроскопия", "restore": None}

        def _title(value=None):
            if value is None:
                return state["title"]
            state["title"] = value

        def _after(_ms, callback):
            state["restore"] = callback
            return "job-1"

        app.title = _title
        app.after = _after
        app.after_cancel = mock.Mock()

        with mock.patch("endohelper.ui.app_menu.save_settings", return_value=True):
            AppMenuMixin.save_settings(app)

        self.assertIn("✓ Сохранено", state["title"])
        self.assertTrue(callable(state["restore"]))
        state["restore"]()
        self.assertEqual(state["title"], "EndoHelper - Гастроскопия")

    def test_show_current_paths_logs_profile_first(self):
        app = _DummyMenu()
        app._get_active_profile_button_label = lambda: "Колоноскопия"

        app.show_current_paths()

        self.assertTrue(app._infos)
        self.assertIn("Колоноскопия", app._infos[0])

    def test_operation_open_table_and_current_paths_follow_selected_base(self):
        app = _DummyMenu()
        app.active_profile_id = "operation"
        app._get_active_profile_spec = lambda: SimpleNamespace(mode_kind="operation")
        base = SimpleNamespace(table_source_id="source_2")
        app.get_selected_operation_base = lambda: base
        app.excel_path_var.set("legacy.xlsx")
        app.operation_table_sources = [
            {"id": "source_1", "excel_path": "one.xlsx"},
            {"id": "source_2", "excel_path": "two.xlsx", "sheet_name": "Второй"},
        ]
        with mock.patch("endohelper.ui.app_menu.os.path.isfile", return_value=True), \
                mock.patch("endohelper.ui.app_menu.open_path") as opened:
            app.open_excel_table()
            app.show_current_paths()
            self.assertIn("Таблица: two.xlsx", app._infos)
            self.assertIn("Лист таблицы: Второй", app._infos)
            base.table_source_id = "source_1"
            app.open_excel_table()
            base.table_source_id = "source_3"
            app.open_excel_table()
            self.assertEqual(opened.call_args_list, [mock.call("two.xlsx"), mock.call("one.xlsx")])
            self.assertIn("Файл 3", app._errors[-1])

    def test_open_table_uses_profile_path_outside_operations(self):
        app = _DummyMenu()
        app.excel_path_var.set("profile.xlsx")
        app.operation_table_sources = [{"id": "source_1", "excel_path": "one.xlsx"}]
        with mock.patch("endohelper.ui.app_menu.os.path.isfile", return_value=True), \
                mock.patch("endohelper.ui.app_menu.open_path") as opened:
            app.open_excel_table()
            opened.assert_called_once_with("profile.xlsx")

    def test_reset_operation_tables_does_not_restore_legacy_path(self):
        app = _DummyMenu()
        app.active_profile_id = "operation"
        app.excel_path_var.set("legacy.xlsx")
        app.operation_table_sources = [{"id": "source_1", "excel_path": "one.xlsx"}]
        values = app._collect_settings_hub_values()
        values["operation_table_sources"] = []
        app._apply_settings_hub_values(values)
        saved = app._build_settings_payload()
        self.assertEqual(saved["excel_path"], "")
        self.assertEqual(saved["operation_table_sources"], [])

    def test_operation_sheet_and_column_shortcuts_open_operation_settings(self):
        app = _DummyMenu()
        app.active_profile_id = "operation"
        app.open_settings_hub = mock.Mock()
        app.open_sheet_selector()
        app.open_column_mapping()
        self.assertEqual(app.open_settings_hub.call_count, 2)

    def test_open_column_mapping_has_no_stray_sheet_selector_refs(self):
        app = _DummyMenu()
        app.column_mapping = {"study_no": "Study Number"}
        app.column_start_cells = {"study_no": "A5"}

        with mock.patch("endohelper.ui.windows.ColumnMappingWindow") as wnd_mock:
            app.open_column_mapping()

        wnd_mock.assert_called_once()
        kwargs = wnd_mock.call_args.kwargs
        self.assertEqual(kwargs["headers"], [])
        self.assertEqual(kwargs["current_mapping"], {"study_no": "Study Number"})
        self.assertEqual(kwargs["current_cells"], {"study_no": "A5"})
        self.assertTrue(app._infos)

    def test_open_column_mapping_returns_created_window(self):
        app = _DummyMenu()
        sentinel_window = object()

        with mock.patch("endohelper.ui.windows.ColumnMappingWindow", return_value=sentinel_window):
            result = app.open_column_mapping()

        self.assertIs(result, sentinel_window)

    def test_open_column_mapping_uses_menu_owner_as_window_parent(self):
        app = _DummyMenu()
        app._app = object()

        with mock.patch("endohelper.ui.windows.ColumnMappingWindow") as wnd_mock:
            app.open_column_mapping()

        args = wnd_mock.call_args.args
        self.assertIs(args[0], app._app)

    def test_open_column_mapping_on_save_uses_service_normalization(self):
        app = _DummyMenu()
        app.column_mapping = {"study_no": "OLD"}
        app.column_start_cells = {"study_no": "a1", "doctor": "c3"}

        with mock.patch("endohelper.ui.windows.ColumnMappingWindow") as wnd_mock:
            app.open_column_mapping()

        callback = wnd_mock.call_args.kwargs["on_save"]
        callback(
            {"study_no": " Study Number ", "doctor": " Doctor ", "unknown": "x"},
            {"study_no": "b7", "doctor": " d9 ", "unknown": "z1"},
        )

        self.assertEqual(app.column_mapping, {"study_no": "Study Number", "doctor": "Doctor"})
        self.assertEqual(app.column_start_cells, {"study_no": "B7", "doctor": "D9"})
        self.assertTrue(app.saved)
        self.assertTrue(app._oks)

    def test_on_toggle_shorten_logs_logs_state(self):
        app = _DummyMenu()
        app.shorten_fio_in_log_var.set(True)

        app.on_toggle_shorten_logs()

        self.assertTrue(app.saved)
        self.assertEqual(len(app._infos), 1)

    def test_show_current_paths_emits_log_lines(self):
        app = _DummyMenu()
        app.template_path_var.set(r"D:\tpl.docx")
        app.default_save_dir_var.set(r"D:\out")
        app.shorten_fio_in_log_var.set(True)
        app.show_base_esophagus_var.set(True)
        app.show_base_duodenum_var.set(True)

        app.show_current_paths()

        self.assertGreaterEqual(len(app._infos), 8)
        self.assertIn(r"D:\tpl.docx", app._infos[1])

    def test_pick_excel_normalizes_and_saves(self):
        app = _DummyMenu()
        with mock.patch("endohelper.ui.app_menu.filedialog.askopenfilename", return_value=r"D:\x\..\data.xlsx"), mock.patch(
            "endohelper.ui.app_menu.normalize_path", return_value=r"D:\data.xlsx"
        ):
            app.pick_excel()

        self.assertEqual(app.excel_path_var.get(), r"D:\data.xlsx")
        self.assertTrue(app.saved)
        self.assertTrue(app._oks)

    def test_open_default_save_dir_logs_error_when_missing(self):
        app = _DummyMenu()
        app.default_save_dir_var.set(r"D:\missing")
        with mock.patch("endohelper.ui.app_menu.open_folder") as open_folder_mock:
            app.open_default_save_dir()

        self.assertTrue(app._errors)
        open_folder_mock.assert_not_called()

    def test_open_sheet_selector_logs_error_when_table_missing(self):
        app = _DummyMenu()
        app.excel_path_var.set("")

        app.open_sheet_selector()

        self.assertTrue(any("Сначала выбери таблицу" in msg for msg in app._errors))

    def test_open_sheet_selector_logs_service_value_error(self):
        app = _DummyMenu()
        app.excel_path_var.set(r"D:\data.xlsx")

        with mock.patch("endohelper.ui.app_menu.os.path.exists", return_value=True), mock.patch(
            "endohelper.ui.app_menu.load_sheet_selector_data", side_effect=ValueError("boom")
        ):
            app.open_sheet_selector()

        self.assertTrue(any("boom" in msg for msg in app._errors))

    def test_open_sheet_selector_apply_and_save(self):
        app = _DummyMenu()
        app.excel_path_var.set(r"D:\data.xlsx")
        app.sheet_name_var.set("ЛистA")
        app.use_active_sheet_var.set(False)

        def button_factory(*args, **kwargs):
            btn = _FakeWidget(*args, **kwargs)
            if kwargs.get("text") == "Сохранить":
                command = kwargs.get("command")
                if command:
                    command()
            return btn

        with mock.patch("endohelper.ui.app_menu.os.path.exists", return_value=True), mock.patch(
            "endohelper.ui.app_menu.load_sheet_selector_data",
            return_value=SimpleNamespace(names=["ЛистA", "ЛистB"], is_excel=False),
        ), mock.patch("endohelper.ui.app_menu.pick_initial_sheet_name", return_value="ЛистB"), mock.patch(
            "endohelper.ui.app_menu.tk.Toplevel", _FakeTopLevel
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Frame", _FakeWidget
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Label", _FakeWidget
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Combobox", _FakeCombobox
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Button", side_effect=button_factory
        ):
            app.open_sheet_selector()

        self.assertEqual(app.sheet_name_var.get(), "ЛистB")
        self.assertFalse(app.use_active_sheet_var.get())
        self.assertTrue(app.saved)
        self.assertTrue(any("Лист таблицы выбран: ЛистB" in msg for msg in app._oks))

    def test_open_sheet_selector_returns_created_window(self):
        app = _DummyMenu()
        app.excel_path_var.set(r"D:\data.xlsx")
        app.sheet_name_var.set("ЛистA")
        app.use_active_sheet_var.set(False)

        with mock.patch("endohelper.ui.app_menu.os.path.exists", return_value=True), mock.patch(
            "endohelper.ui.app_menu.load_sheet_selector_data",
            return_value=SimpleNamespace(names=["ЛистA", "ЛистB"], is_excel=False),
        ), mock.patch("endohelper.ui.app_menu.pick_initial_sheet_name", return_value="ЛистA"), mock.patch(
            "endohelper.ui.app_menu.tk.Toplevel", _FakeTopLevel
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Frame", _FakeWidget
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Label", _FakeWidget
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Combobox", _FakeCombobox
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Button", _FakeWidget
        ):
            result = app.open_sheet_selector()

        self.assertIsInstance(result, _FakeTopLevel)

    def test_open_sheet_selector_uses_menu_owner_as_window_parent(self):
        app = _DummyMenu()
        app.excel_path_var.set(r"D:\data.xlsx")
        app.sheet_name_var.set("ЛистA")
        app.use_active_sheet_var.set(False)
        app._app = object()
        captured = {"master": None}

        def top_level_factory(master):
            captured["master"] = master
            return _FakeTopLevel()

        with mock.patch("endohelper.ui.app_menu.os.path.exists", return_value=True), mock.patch(
            "endohelper.ui.app_menu.load_sheet_selector_data",
            return_value=SimpleNamespace(names=["ЛистA", "ЛистB"], is_excel=False),
        ), mock.patch("endohelper.ui.app_menu.pick_initial_sheet_name", return_value="ЛистA"), mock.patch(
            "endohelper.ui.app_menu.tk.Toplevel", side_effect=top_level_factory
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Frame", _FakeWidget
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Label", _FakeWidget
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Combobox", _FakeCombobox
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Button", _FakeWidget
        ):
            app.open_sheet_selector()

        self.assertIs(captured["master"], app._app)

    def test_open_sheet_selector_apply_and_save_with_excel_active_sheet(self):
        app = _DummyMenu()
        app.excel_path_var.set(r"D:\data.xlsx")
        app.sheet_name_var.set("ЛистA")
        app.use_active_sheet_var.set(True)

        def button_factory(*args, **kwargs):
            btn = _FakeWidget(*args, **kwargs)
            if kwargs.get("text") == "Сохранить":
                command = kwargs.get("command")
                if command:
                    command()
            return btn

        with mock.patch("endohelper.ui.app_menu.os.path.exists", return_value=True), mock.patch(
            "endohelper.ui.app_menu.load_sheet_selector_data",
            return_value=SimpleNamespace(names=["ЛистA", "ЛистB"], is_excel=True),
        ), mock.patch("endohelper.ui.app_menu.pick_initial_sheet_name", return_value="ЛистB"), mock.patch(
            "endohelper.ui.app_menu.tk.Toplevel", _FakeTopLevel
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Frame", _FakeWidget
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Label", _FakeWidget
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Combobox", _FakeCombobox
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Checkbutton", _FakeWidget
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Button", side_effect=button_factory
        ):
            app.open_sheet_selector()

        self.assertEqual(app.sheet_name_var.get(), "ЛистB")
        self.assertTrue(app.use_active_sheet_var.get())
        self.assertTrue(app.saved)
        self.assertTrue(any("Лист таблицы выбран: ЛистB" in msg for msg in app._oks))

    def test_open_sheet_selector_cancel_does_not_mutate_use_active_sheet_var(self):
        app = _DummyMenu()
        app.excel_path_var.set(r"D:\data.xlsx")
        app.sheet_name_var.set("ЛистA")
        app.use_active_sheet_var.set(False)

        class _ToggleCheckbutton(_FakeWidget):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                var = kwargs.get("variable")
                if var is not None:
                    try:
                        var.set(True)
                    except Exception:
                        pass

        def button_factory(*args, **kwargs):
            btn = _FakeWidget(*args, **kwargs)
            if kwargs.get("text") == "Отмена":
                command = kwargs.get("command")
                if command:
                    command()
            return btn

        with mock.patch("endohelper.ui.app_menu.os.path.exists", return_value=True), mock.patch(
            "endohelper.ui.app_menu.load_sheet_selector_data",
            return_value=SimpleNamespace(names=["ЛистA", "ЛистB"], is_excel=True),
        ), mock.patch("endohelper.ui.app_menu.pick_initial_sheet_name", return_value="ЛистB"), mock.patch(
            "endohelper.ui.app_menu.tk.Toplevel", _FakeTopLevel
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Frame", _FakeWidget
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Label", _FakeWidget
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Combobox", _FakeCombobox
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Checkbutton", _ToggleCheckbutton
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Button", side_effect=button_factory
        ):
            app.open_sheet_selector()

        self.assertFalse(app.use_active_sheet_var.get())
        self.assertFalse(app.saved)

    def test_open_sheet_selector_does_not_attach_trace_to_app_var(self):
        app = _DummyMenu()
        app.excel_path_var.set(r"D:\data.xlsx")
        app.use_active_sheet_var.set(False)

        def button_factory(*args, **kwargs):
            btn = _FakeWidget(*args, **kwargs)
            if kwargs.get("text") == "Отмена":
                command = kwargs.get("command")
                if command:
                    command()
            return btn

        with mock.patch("endohelper.ui.app_menu.os.path.exists", return_value=True), mock.patch(
            "endohelper.ui.app_menu.load_sheet_selector_data",
            return_value=SimpleNamespace(names=["ЛистA", "ЛистB"], is_excel=True),
        ), mock.patch("endohelper.ui.app_menu.pick_initial_sheet_name", return_value="ЛистA"), mock.patch(
            "endohelper.ui.app_menu.tk.Toplevel", _FakeTopLevel
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Frame", _FakeWidget
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Label", _FakeWidget
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Combobox", _FakeCombobox
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Checkbutton", _FakeWidget
        ), mock.patch(
            "endohelper.ui.app_menu.ttk.Button", side_effect=button_factory
        ):
            app.open_sheet_selector()
            app.open_sheet_selector()

        self.assertEqual(len(app.use_active_sheet_var._callbacks), 0)

    def test_rebuild_base_section_menu_uses_profile_titles_and_visibility(self):
        app = _DummyMenu()
        app._base_menu = _FakeMenu()
        app._get_section_titles = lambda: {
            "esophagus": "Трахея",
            "stomach": "Главные и сегментарные бронхи",
            "duodenum": "",
        }
        app._get_visible_sections = lambda: ("esophagus", "stomach")

        app._rebuild_base_section_menu()

        labels = [item.get("label") for item in app._base_menu.items]
        self.assertEqual(labels, ["Трахея", "Главные и сегментарные бронхи"])

    def test_export_active_profile_bundle_calls_service(self):
        app = _DummyMenu()
        app.active_profile_id = "colonoscopy"

        with mock.patch(
            "endohelper.ui.app_menu.filedialog.asksaveasfilename",
            return_value=r"D:\out\colono.ehprofile.zip",
        ), mock.patch(
            "endohelper.ui.app_menu.get_app_dir",
            return_value=r"D:\app",
        ), mock.patch(
            "endohelper.ui.app_menu.export_profile_bundle_data",
            return_value=SimpleNamespace(
                bundle_path=r"D:\out\colono.ehprofile.zip",
                files_count=7,
                profile_ids=("colonoscopy",),
            ),
        ) as export_mock:
            app.export_active_profile_bundle()

        export_mock.assert_called_once_with(
            app_dir=r"D:\app",
            profile_id="colonoscopy",
            destination_path=r"D:\out\colono.ehprofile.zip",
        )
        self.assertTrue(any("Профиль экспортирован" in msg for msg in app._oks))

    def test_import_profile_bundle_merge_reloads_active_profile(self):
        app = _DummyMenu()
        applied_payloads = []
        app._load_profile_settings = lambda profile_id: {"sheet_name": f"Импорт-{profile_id}"}
        app._apply_profile_settings = lambda settings: applied_payloads.append(dict(settings))

        with mock.patch(
            "endohelper.ui.app_menu.filedialog.askopenfilename",
            return_value=r"D:\in\bundle.ehprofile.zip",
        ), mock.patch(
            "endohelper.ui.app_menu.get_app_dir",
            return_value=r"D:\app",
        ), mock.patch(
            "endohelper.ui.app_menu.messagebox.askyesnocancel",
            return_value=False,
        ), mock.patch(
            "endohelper.ui.app_menu.preview_profile_bundle_data",
            return_value=SimpleNamespace(
                bundle_path=r"D:\in\bundle.ehprofile.zip",
                profile_ids=("gastroscopy",),
                mode="merge",
                profile_previews=(),
                diff_rows=(),
                doc_files_count=0,
            ),
        ), mock.patch(
            "endohelper.ui.app_menu.AppMenuMixin._confirm_import_preview",
            return_value=True,
        ), mock.patch(
            "endohelper.ui.app_menu.import_profile_bundle_data",
            return_value=SimpleNamespace(
                bundle_path=r"D:\in\bundle.ehprofile.zip",
                profile_ids=("gastroscopy",),
                files_count=11,
                mode="merge",
            ),
        ) as import_mock:
            app.import_profile_bundle()

        import_mock.assert_called_once_with(
            app_dir=r"D:\app",
            bundle_path=r"D:\in\bundle.ehprofile.zip",
            mode="merge",
        )
        self.assertEqual(len(applied_payloads), 1)
        self.assertEqual(applied_payloads[0]["sheet_name"], "Импорт-gastroscopy")
        self.assertEqual(app.loaded_text_variants, 1)
        self.assertTrue(any("Импорт завершён" in msg for msg in app._oks))

    def test_import_profile_bundle_cancelled_after_preview(self):
        app = _DummyMenu()

        with mock.patch(
            "endohelper.ui.app_menu.filedialog.askopenfilename",
            return_value=r"D:\in\bundle.ehprofile.zip",
        ), mock.patch(
            "endohelper.ui.app_menu.get_app_dir",
            return_value=r"D:\app",
        ), mock.patch(
            "endohelper.ui.app_menu.messagebox.askyesnocancel",
            return_value=False,
        ), mock.patch(
            "endohelper.ui.app_menu.preview_profile_bundle_data",
            return_value=SimpleNamespace(
                bundle_path=r"D:\in\bundle.ehprofile.zip",
                profile_ids=("gastroscopy",),
                mode="merge",
                profile_previews=(),
                diff_rows=(),
                doc_files_count=0,
            ),
        ), mock.patch(
            "endohelper.ui.app_menu.AppMenuMixin._confirm_import_preview",
            return_value=False,
        ), mock.patch(
            "endohelper.ui.app_menu.import_profile_bundle_data",
        ) as import_mock:
            app.import_profile_bundle()

        import_mock.assert_not_called()
        self.assertTrue(any("предпросмотра" in msg for msg in app._infos))

    def test_import_profile_bundle_with_selected_scopes_passes_include_scopes(self):
        app = _DummyMenu()

        with mock.patch(
            "endohelper.ui.app_menu.filedialog.askopenfilename",
            return_value=r"D:\in\bundle.ehprofile.zip",
        ), mock.patch(
            "endohelper.ui.app_menu.get_app_dir",
            return_value=r"D:\app",
        ), mock.patch(
            "endohelper.ui.app_menu.messagebox.askyesnocancel",
            return_value=False,
        ), mock.patch(
            "endohelper.ui.app_menu.preview_profile_bundle_data",
            return_value=SimpleNamespace(
                bundle_path=r"D:\in\bundle.ehprofile.zip",
                profile_ids=("gastroscopy",),
                mode="merge",
                profile_previews=(),
                diff_rows=(),
                doc_files_count=0,
            ),
        ), mock.patch(
            "endohelper.ui.app_menu.AppMenuMixin._confirm_import_preview",
            return_value=(True, ("settings",)),
        ), mock.patch(
            "endohelper.ui.app_menu.import_profile_bundle_data",
            return_value=SimpleNamespace(
                bundle_path=r"D:\in\bundle.ehprofile.zip",
                profile_ids=("gastroscopy",),
                files_count=1,
                mode="merge",
            ),
        ) as import_mock:
            app.import_profile_bundle()

        import_mock.assert_called_once_with(
            app_dir=r"D:\app",
            bundle_path=r"D:\in\bundle.ehprofile.zip",
            mode="merge",
            include_scopes=("settings",),
        )

    def test_confirm_import_preview_uses_window(self):
        app = _DummyMenu()
        app._app = object()
        preview = SimpleNamespace(diff_rows=(), profile_previews=(), mode="merge")
        _FakeImportPreviewWindow.called_args = None
        with mock.patch("endohelper.ui.app_menu.ImportPreviewWindow", _FakeImportPreviewWindow):
            self.assertTrue(app._confirm_import_preview(preview))
        args = _FakeImportPreviewWindow.called_args or ()
        self.assertIs(args[0], app._app)

    def test_open_replacements_window_uses_menu_owner_as_window_parent(self):
        app = _DummyMenu()
        app._app = object()
        _FakeReplacementsWindow.called_args = None
        _FakeReplacementsWindow.called_kwargs = None

        with mock.patch("endohelper.ui.app_menu_bundle.ReplacementsWindow", _FakeReplacementsWindow):
            app.open_replacements_window()

        args = _FakeReplacementsWindow.called_args or ()
        self.assertIs(args[0], app._app)

    def test_apply_settings_hub_values_reloads_texts_on_change(self):
        app = _DummyMenu()
        app.texts_dir_var.set(r"D:\old_texts")

        app._apply_settings_hub_values(
            {
                "excel_path": r"D:\data.xlsx",
                "sheet_name": "Лист1",
                "use_active_sheet": False,
                "template_path": r"D:\tpl.docx",
                "texts_dir": r"D:\new_texts",
                "default_save_dir": r"D:\out",
            }
        )

        self.assertEqual(app.excel_path_var.get(), r"D:\data.xlsx")
        self.assertEqual(app.sheet_name_var.get(), "Лист1")
        self.assertEqual(app.template_path_var.get(), r"D:\tpl.docx")
        self.assertEqual(app.default_save_dir_var.get(), r"D:\out")
        self.assertEqual(app.texts_dir_var.get(), r"D:\new_texts")
        self.assertEqual(app.preserved_text_variants, 1)
        self.assertEqual(app.loaded_text_variants, 0)
        self.assertTrue(app.saved)

    def test_apply_settings_hub_values_does_not_reload_texts_when_same(self):
        app = _DummyMenu()
        app.texts_dir_var.set(r"D:\texts")

        app._apply_settings_hub_values(
            {
                "excel_path": "",
                "sheet_name": "",
                "use_active_sheet": False,
                "template_path": "",
                "texts_dir": r"D:\texts",
                "default_save_dir": "",
            }
        )

        self.assertEqual(app.loaded_text_variants, 0)
        self.assertEqual(app.preserved_text_variants, 0)
        self.assertTrue(app.saved)

    def test_apply_settings_hub_values_persists_operation_table_sources(self):
        app = _DummyMenu()
        app.active_profile_id = "operation"

        app._apply_settings_hub_values(
            {
                "excel_path": "",
                "sheet_name": "",
                "use_active_sheet": False,
                "template_path": "",
                "texts_dir": r"D:\protocol_texts_operation",
                "default_save_dir": "",
                "operation_table_sources": [
                    {
                        "id": "source_1",
                        "title": "Файл 1",
                        "excel_path": r"D:\gastro.xlsx",
                        "sheet_name": "Лист1",
                        "use_active_sheet": False,
                        "column_mapping": {"study_no": "№"},
                        "column_start_cells": {"study_no": "A5"},
                    },
                    {
                        "id": "source_2",
                        "title": "Файл 2",
                        "excel_path": r"D:\colono.xlsx",
                        "sheet_name": "",
                        "use_active_sheet": True,
                        "column_mapping": {"study_no": "N"},
                        "column_start_cells": {},
                    },
                ],
                "operation_default_table_source_id": "source_1",
            }
        )

        self.assertEqual(len(app.operation_table_sources), 2)
        self.assertEqual(app.operation_table_sources[0]["excel_path"], r"D:\gastro.xlsx")
        self.assertEqual(app.operation_table_sources[1]["excel_path"], r"D:\colono.xlsx")
        self.assertEqual(app.operation_default_table_source_id, "source_1")
        self.assertTrue(app.saved)

    def test_apply_settings_hub_values_keeps_non_first_operation_source_ids(self):
        app = _DummyMenu()
        app.active_profile_id = "operation"

        app._apply_settings_hub_values(
            {
                "excel_path": "",
                "sheet_name": "",
                "use_active_sheet": False,
                "template_path": "",
                "texts_dir": r"D:\protocol_texts_operation",
                "default_save_dir": "",
                "operation_table_sources": [
                    {
                        "id": "source_2",
                        "title": "Файл 2",
                        "excel_path": r"D:\colono.xlsx",
                        "sheet_name": "",
                        "use_active_sheet": True,
                        "column_mapping": {"study_no": "N"},
                        "column_start_cells": {},
                    },
                    {
                        "id": "source_3",
                        "title": "Файл 3",
                        "excel_path": r"D:\broncho.xlsx",
                        "sheet_name": "Sheet3",
                        "use_active_sheet": False,
                        "column_mapping": {"study_no": "No"},
                        "column_start_cells": {"study_no": "B7"},
                    },
                ],
                "operation_default_table_source_id": "source_2",
            }
        )

        self.assertEqual([item["id"] for item in app.operation_table_sources], ["source_2", "source_3"])
        self.assertEqual(app.operation_table_sources[0]["excel_path"], r"D:\colono.xlsx")
        self.assertEqual(app.operation_table_sources[1]["excel_path"], r"D:\broncho.xlsx")
        self.assertEqual(app.operation_default_table_source_id, "source_2")

    def test_operation_settings_hub_round_trip_keeps_source_rows_on_reopen(self):
        app = _DummyMenu()
        app.active_profile_id = "operation"

        payload = {
            "excel_path": "",
            "sheet_name": "",
            "use_active_sheet": False,
            "template_path": "",
            "texts_dir": r"D:\protocol_texts_operation",
            "default_save_dir": "",
            "conclusion_dragdrop_enabled": True,
            "operation_table_sources": [
                {
                    "id": "source_2",
                    "title": "Файл 2",
                    "excel_path": r"D:\colono.xlsx",
                    "sheet_name": "Лист2",
                    "use_active_sheet": False,
                    "column_mapping": {"study_no": "N"},
                    "column_start_cells": {"study_no": "B7"},
                },
                {
                    "id": "source_3",
                    "title": "Файл 3",
                    "excel_path": r"D:\broncho.xlsx",
                    "sheet_name": "",
                    "use_active_sheet": True,
                    "column_mapping": {"study_no": "No"},
                    "column_start_cells": {},
                },
            ],
            "operation_default_table_source_id": "source_2",
        }

        app._apply_settings_hub_values(payload)
        reopened = app._collect_settings_hub_values()

        self.assertEqual(
            reopened["operation_table_sources"],
            [
                {
                    "id": "source_2",
                    "title": "Файл 2",
                    "excel_path": r"D:\colono.xlsx",
                    "sheet_name": "Лист2",
                    "use_active_sheet": False,
                    "column_mapping": {"study_no": "N"},
                    "column_start_cells": {"study_no": "B7"},
                },
                {
                    "id": "source_3",
                    "title": "Файл 3",
                    "excel_path": r"D:\broncho.xlsx",
                    "sheet_name": "",
                    "use_active_sheet": True,
                    "column_mapping": {"study_no": "No"},
                    "column_start_cells": {},
                },
            ],
        )
        self.assertEqual(reopened["operation_default_table_source_id"], "source_2")

    def test_open_settings_hub_uses_window(self):
        app = _DummyMenu()
        app._app = object()
        _FakeSettingsHubWindow.called_args = None
        _FakeSettingsHubWindow.called_kwargs = None
        _FakeSettingsHubWindow.show_modal_called = False

        with mock.patch("endohelper.ui.app_menu.SettingsHubWindow", _FakeSettingsHubWindow), mock.patch(
            "endohelper.ui.app_menu.get_app_dir", return_value=r"D:\app"
        ):
            app.open_settings_hub()

        self.assertTrue(_FakeSettingsHubWindow.show_modal_called)
        args = _FakeSettingsHubWindow.called_args or ()
        self.assertIs(args[0], app._app)
        kwargs = _FakeSettingsHubWindow.called_kwargs or {}
        self.assertIn("values", kwargs)
        self.assertEqual(kwargs.get("app_dir"), r"D:\app")
        self.assertTrue(callable(kwargs.get("on_apply")))


if __name__ == "__main__":
    unittest.main()

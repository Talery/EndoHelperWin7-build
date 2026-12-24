import unittest
from types import SimpleNamespace
from unittest import mock

from endohelper.ui.app_menu_pickers_selectors import AppMenuPickersSelectorsMixin


class _Var:
    def __init__(self, value=""):
        self._value = value

    def get(self):
        return self._value

    def set(self, value):
        self._value = value


class _FakeWorker:
    def __init__(self):
        self.job = None

    def submit(self, op_name, target, on_success, on_error):
        self.job = (op_name, target, on_success, on_error)
        return 7

    def run_success(self):
        _op_name, target, on_success, _on_error = self.job
        on_success(target())


class _FakeWindow:
    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs
        self.set_headers_calls = []

    def set_headers(self, headers, info_message=""):
        self.set_headers_calls.append((list(headers), info_message))

    def winfo_exists(self):
        return True


class _DummyMenu(AppMenuPickersSelectorsMixin):
    def __init__(self):
        self.excel_path_var = _Var(r"D:\data.xlsx")
        self.sheet_name_var = _Var("Лист1")
        self.use_active_sheet_var = _Var(True)
        self.column_mapping = {"study_no": "№"}
        self.column_start_cells = {"study_no": "A5"}
        self.background_worker = _FakeWorker()
        self._app = object()
        self._errors = []
        self._infos = []
        self._oks = []
        self.saved = False

    def _resolve_menu_owner(self):
        return self._app

    def save_settings(self):
        self.saved = True

    def log_err(self, msg):
        self._errors.append(msg)

    def log_info(self, msg):
        self._infos.append(msg)

    def log_ok(self, msg):
        self._oks.append(msg)


class TestAppMenuPickersSelectors(unittest.TestCase):
    def test_open_column_mapping_loads_headers_in_background(self):
        app = _DummyMenu()
        created = {}

        def fake_build_data(**kwargs):
            get_headers = kwargs["get_table_headers"]
            headers = get_headers(kwargs["table_path"], "Лист1", True)
            return SimpleNamespace(
                headers=headers,
                current_mapping=dict(kwargs["current_mapping"] or {}),
                current_cells=dict(kwargs["current_cells"] or {}),
                info_message=None,
            )

        def fake_window_factory(*args, **kwargs):
            created["window"] = _FakeWindow(*args, **kwargs)
            return created["window"]

        with mock.patch("endohelper.ui.app_menu_pickers.os.path.exists", return_value=True), mock.patch(
            "endohelper.ui.windows.ColumnMappingWindow",
            side_effect=fake_window_factory,
        ), mock.patch(
            "endohelper.ui.app_menu_pickers.build_column_mapping_dialog_data",
            side_effect=fake_build_data,
        ), mock.patch(
            "endohelper.ui.app_utils.get_table_headers",
            return_value=["№ исследования", "Пациент"],
        ):
            result = app.open_column_mapping()
            app.background_worker.run_success()

        fake_window = created["window"]
        self.assertIs(result, fake_window)
        self.assertEqual(fake_window.kwargs["headers"], [])
        self.assertIn("Загружаю", str(fake_window.kwargs.get("info_message", "")))
        self.assertEqual(fake_window.set_headers_calls, [(["№ исследования", "Пациент"], None)])


if __name__ == "__main__":
    unittest.main()

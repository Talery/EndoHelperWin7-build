import unittest
from unittest import mock

from endohelper.core.services.operation_table_sources_service import MAX_OPERATION_TABLE_SOURCES
from endohelper.ui.windows_settings_hub_paths import SettingsHubPathsMixin
from endohelper.ui.windows_settings_hub_state_operation_list import SettingsHubStateOperationListMixin


class _Var:
    def __init__(self, value=None):
        self._value = value

    def get(self):
        return self._value

    def set(self, value):
        self._value = value


class _FakeHub(SettingsHubPathsMixin, SettingsHubStateOperationListMixin):
    def __init__(self):
        self._app_dir = r"D:\EndoHelperWin7"
        self._operation_table_sources = []
        self.operation_source_excel_vars = [_Var("") for _ in range(MAX_OPERATION_TABLE_SOURCES)]
        self.operation_source_sheet_name_vars = [_Var("") for _ in range(MAX_OPERATION_TABLE_SOURCES)]
        self.operation_source_use_active_vars = [_Var(False) for _ in range(MAX_OPERATION_TABLE_SOURCES)]
        self.operation_source_sheet_summary_vars = [_Var("") for _ in range(MAX_OPERATION_TABLE_SOURCES)]
        self._changed_calls = 0

    @staticmethod
    def _to_text(value):
        return str(value or "").strip()

    def _normalize_path(self, value):
        return str(value or "").replace(r"\x\..", "")

    def _on_values_changed(self):
        self._changed_calls += 1

    def _open_folder_callback(self, _path):
        return None


class TestWindowsSettingsHubPaths(unittest.TestCase):
    def test_pick_operation_source_excel_path_updates_slot_and_var(self):
        hub = _FakeHub()

        with mock.patch(
            "endohelper.ui.windows_settings_hub_paths.filedialog.askopenfilename",
            return_value=r"D:\x\..\colono.xlsx",
        ):
            hub._pick_operation_source_excel_path(1)

        self.assertEqual(hub.operation_source_excel_vars[1].get(), r"D:\colono.xlsx")
        self.assertEqual(hub._operation_table_sources[1]["id"], "source_2")
        self.assertEqual(hub._operation_table_sources[1]["excel_path"], r"D:\colono.xlsx")
        self.assertEqual(hub._changed_calls, 1)

    def test_pick_operation_source_excel_path_ignores_cancel(self):
        hub = _FakeHub()

        with mock.patch(
            "endohelper.ui.windows_settings_hub_paths.filedialog.askopenfilename",
            return_value="",
        ):
            hub._pick_operation_source_excel_path(2)

        self.assertEqual(hub.operation_source_excel_vars[2].get(), "")
        self.assertEqual(hub._operation_table_sources, [])
        self.assertEqual(hub._changed_calls, 0)


if __name__ == "__main__":
    unittest.main()

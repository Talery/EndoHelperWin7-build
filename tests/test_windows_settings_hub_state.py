import unittest

from endohelper.core.services.operation_table_sources_service import MAX_OPERATION_TABLE_SOURCES
from endohelper.ui.windows_settings_hub_state_operation_edit import SettingsHubStateOperationEditMixin


class _Var:
    def __init__(self, value=None):
        self._value = value
        self._callbacks = []

    def get(self):
        return self._value

    def set(self, value):
        self._value = value
        for callback in list(self._callbacks):
            try:
                callback()
            except Exception:
                pass

    def trace_add(self, _mode, callback):
        self._callbacks.append(lambda: callback())
        return str(len(self._callbacks))


class _FakeSettingsHubState(SettingsHubStateOperationEditMixin):
    def __init__(self):
        self._trace_lock = False
        self._mode_kind = "operation"
        self._on_apply = None
        self._get_values = None
        self._operation_default_table_source_id = ""
        self._operation_table_sources = []
        self._initial_values = {}
        self._sheet_summary_var = _Var("")
        self._dirty_var = _Var("")
        self._search_hint_var = _Var("")
        self._hotkey_vars = {}
        self.excel_path_var = _Var("")
        self.sheet_name_var = _Var("")
        self.use_active_sheet_var = _Var(False)
        self.template_path_var = _Var("")
        self.consent_template_path_var = _Var("")
        self.texts_dir_var = _Var("")
        self.default_save_dir_var = _Var("")
        self.conclusion_dragdrop_enabled_var = _Var(True)
        self.operation_source_excel_vars = [_Var("") for _ in range(MAX_OPERATION_TABLE_SOURCES)]
        self.operation_source_sheet_name_vars = [_Var("") for _ in range(MAX_OPERATION_TABLE_SOURCES)]
        self.operation_source_use_active_vars = [_Var(False) for _ in range(MAX_OPERATION_TABLE_SOURCES)]
        self.operation_source_sheet_summary_vars = [_Var("") for _ in range(MAX_OPERATION_TABLE_SOURCES)]

    @staticmethod
    def _to_text(value):
        return str(value or "").strip()

    @staticmethod
    def _to_bool(value):
        return bool(value)

    def _update_sheet_summary(self):
        return None

    def _update_dirty_state(self):
        return None

    def _validate_all(self):
        return None


class TestWindowsSettingsHubState(unittest.TestCase):
    def test_collect_values_uses_three_fixed_operation_slots(self):
        state = _FakeSettingsHubState()
        state._set_values(
            {
                "excel_path": "",
                "sheet_name": "",
                "use_active_sheet": False,
                "template_path": "",
                "texts_dir": "",
                "default_save_dir": "",
                "conclusion_dragdrop_enabled": True,
                "hotkeys_map": {},
                "operation_table_sources": [],
                "operation_default_table_source_id": "",
            }
        )

        state.operation_source_excel_vars[0].set("D:/one.xlsx")
        state.operation_source_sheet_name_vars[0].set("\u041b\u0438\u0441\u04421")
        state.operation_source_excel_vars[2].set("D:/three.xlsx")
        state.operation_source_use_active_vars[2].set(True)

        values = state._collect_values()

        self.assertEqual(
            values["operation_table_sources"],
            [
                {
                    "id": "source_1",
                    "title": "\u0424\u0430\u0439\u043b 1",
                    "excel_path": "D:/one.xlsx",
                    "sheet_name": "\u041b\u0438\u0441\u04421",
                    "use_active_sheet": False,
                    "column_mapping": {},
                    "column_start_cells": {},
                },
                {
                    "id": "source_3",
                    "title": "\u0424\u0430\u0439\u043b 3",
                    "excel_path": "D:/three.xlsx",
                    "sheet_name": "",
                    "use_active_sheet": True,
                    "column_mapping": {},
                    "column_start_cells": {},
                },
            ],
        )

    def test_set_values_updates_sheet_summaries_for_each_slot(self):
        state = _FakeSettingsHubState()
        state._set_values(
            {
                "excel_path": "",
                "sheet_name": "",
                "use_active_sheet": False,
                "template_path": "",
                "texts_dir": "",
                "default_save_dir": "",
                "conclusion_dragdrop_enabled": True,
                "hotkeys_map": {},
                "operation_table_sources": [
                    {
                        "id": "source_1",
                        "title": "\u0424\u0430\u0439\u043b 1",
                        "excel_path": "D:/one.xlsx",
                        "sheet_name": "\u041b\u0438\u0441\u04421",
                    },
                    {
                        "id": "source_2",
                        "title": "\u0424\u0430\u0439\u043b 2",
                        "excel_path": "D:/two.xlsx",
                        "use_active_sheet": True,
                    },
                ],
                "operation_default_table_source_id": "",
            }
        )

        self.assertEqual(state.operation_source_sheet_summary_vars[0].get(), "\u041b\u0438\u0441\u0442: \u041b\u0438\u0441\u04421")
        self.assertEqual(
            state.operation_source_sheet_summary_vars[1].get(),
            "\u0418\u0441\u043f\u043e\u043b\u044c\u0437\u0443\u0435\u0442\u0441\u044f \u0430\u043a\u0442\u0438\u0432\u043d\u044b\u0439 \u043b\u0438\u0441\u0442 Excel",
        )
        self.assertEqual(
            state.operation_source_sheet_summary_vars[2].get(),
            "\u041b\u0438\u0441\u0442 \u043d\u0435 \u0432\u044b\u0431\u0440\u0430\u043d",
        )

    def test_opening_settings_keeps_sparse_sources_aligned_for_validation(self):
        state = _FakeSettingsHubState()
        state._operation_table_sources = [{"id": "source_3", "excel_path": "three.xlsx"}]
        state._sync_operation_source_slots_to_vars()
        self.assertEqual([item["excel_path"] for item in state._operation_table_sources],
                         ["", "", "three.xlsx"])

    def test_imported_id_does_not_replace_numbered_source_or_lose_binding(self):
        state = _FakeSettingsHubState()
        state._set_values({
            "operation_table_sources": [
                {"id": "custom", "title": "Свой журнал", "excel_path": "two.xlsx"},
                {"id": "source_1", "title": "Файл 1", "excel_path": "one.xlsx"},
            ],
            "operation_default_table_source_id": "custom",
        })
        self.assertEqual(state.operation_source_excel_vars[0].get(), "one.xlsx")
        state.operation_source_excel_vars[1].set("new.xlsx")
        values = state._collect_values()
        self.assertEqual(values["operation_default_table_source_id"], "custom")
        self.assertEqual([(s["id"], s["excel_path"]) for s in values["operation_table_sources"]],
                         [("source_1", "one.xlsx"), ("custom", "new.xlsx")])

        state._delete_operation_source(1)
        remaining = state._collect_values()
        self.assertEqual([item["id"] for item in remaining["operation_table_sources"]], ["source_1"])
        self.assertEqual(remaining["operation_default_table_source_id"], "source_1")

    def test_set_values_keeps_explicit_source_slot_ids(self):
        state = _FakeSettingsHubState()
        state._set_values(
            {
                "excel_path": "",
                "sheet_name": "",
                "use_active_sheet": False,
                "template_path": "",
                "texts_dir": "",
                "default_save_dir": "",
                "conclusion_dragdrop_enabled": True,
                "hotkeys_map": {},
                "operation_table_sources": [
                    {
                        "id": "source_2",
                        "title": "\u0424\u0430\u0439\u043b 2",
                        "excel_path": "D:/two.xlsx",
                        "sheet_name": "\u041b\u0438\u0441\u04422",
                    },
                    {
                        "id": "source_3",
                        "title": "\u0424\u0430\u0439\u043b 3",
                        "excel_path": "D:/three.xlsx",
                        "use_active_sheet": True,
                    },
                ],
                "operation_default_table_source_id": "source_2",
            }
        )

        self.assertEqual(state.operation_source_excel_vars[0].get(), "")
        self.assertEqual(state.operation_source_excel_vars[1].get(), "D:/two.xlsx")
        self.assertEqual(state.operation_source_sheet_name_vars[1].get(), "\u041b\u0438\u0441\u04422")
        self.assertEqual(state.operation_source_excel_vars[2].get(), "D:/three.xlsx")
        self.assertTrue(state.operation_source_use_active_vars[2].get())

        values = state._collect_values()

        self.assertEqual(
            values["operation_table_sources"],
            [
                {
                    "id": "source_2",
                    "title": "\u0424\u0430\u0439\u043b 2",
                    "excel_path": "D:/two.xlsx",
                    "sheet_name": "\u041b\u0438\u0441\u04422",
                    "use_active_sheet": False,
                    "column_mapping": {},
                    "column_start_cells": {},
                },
                {
                    "id": "source_3",
                    "title": "\u0424\u0430\u0439\u043b 3",
                    "excel_path": "D:/three.xlsx",
                    "sheet_name": "",
                    "use_active_sheet": True,
                    "column_mapping": {},
                    "column_start_cells": {},
                },
            ],
        )
        self.assertEqual(values["operation_default_table_source_id"], "source_2")

    def test_set_operation_source_item_keeps_other_slots_when_traces_fire(self):
        state = _FakeSettingsHubState()
        state._set_values(
            {
                "excel_path": "",
                "sheet_name": "",
                "use_active_sheet": False,
                "template_path": "",
                "texts_dir": "",
                "default_save_dir": "",
                "conclusion_dragdrop_enabled": True,
                "hotkeys_map": {},
                "operation_table_sources": [
                    {
                        "id": "source_1",
                        "title": "\u0424\u0430\u0439\u043b 1",
                        "excel_path": "D:/one.xlsx",
                        "sheet_name": "\u041b\u0438\u0441\u04421",
                    }
                ],
                "operation_default_table_source_id": "source_1",
            }
        )

        state._set_operation_source_item(
            1,
            {
                "id": "source_2",
                "title": "\u0424\u0430\u0439\u043b 2",
                "excel_path": "D:/two.xlsx",
                "sheet_name": "",
                "use_active_sheet": True,
                "column_mapping": {},
                "column_start_cells": {},
            },
        )

        values = state._collect_values()

        self.assertEqual(
            values["operation_table_sources"],
            [
                {
                    "id": "source_1",
                    "title": "\u0424\u0430\u0439\u043b 1",
                    "excel_path": "D:/one.xlsx",
                    "sheet_name": "\u041b\u0438\u0441\u04421",
                    "use_active_sheet": False,
                    "column_mapping": {},
                    "column_start_cells": {},
                },
                {
                    "id": "source_2",
                    "title": "\u0424\u0430\u0439\u043b 2",
                    "excel_path": "D:/two.xlsx",
                    "sheet_name": "",
                    "use_active_sheet": True,
                    "column_mapping": {},
                    "column_start_cells": {},
                },
            ],
        )


if __name__ == "__main__":
    unittest.main()

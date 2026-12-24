import unittest
from unittest import mock

from endohelper.engines.sheet_ods import OdsSheetEngine
from endohelper.engines.sheet_xlsx_openpyxl import XlsxSheetEngine

from endohelper.core.services.sheet_service import (
    SheetSelectionResult,
    SheetSelectorData,
    SheetSelectorUiState,
    build_sheet_selector_ui_state,
    load_sheet_selector_data,
    pick_initial_sheet_name,
    pick_sheet_engine,
    resolve_sheet_selection_save,
)


class TestSheetService(unittest.TestCase):
    def test_pick_sheet_engine_for_xlsx(self):
        engine, is_excel = pick_sheet_engine(r"D:\tmp\data.xlsx")
        self.assertIsInstance(engine, XlsxSheetEngine)
        self.assertTrue(is_excel)

    def test_pick_sheet_engine_for_ods(self):
        engine, is_excel = pick_sheet_engine(r"D:\tmp\data.ods")
        self.assertIsInstance(engine, OdsSheetEngine)
        self.assertFalse(is_excel)

    def test_pick_sheet_engine_unsupported_extension(self):
        with self.assertRaises(ValueError):
            pick_sheet_engine(r"D:\tmp\data.csv")

    def test_load_sheet_selector_data_returns_names(self):
        engine = mock.Mock()
        engine.list_sheet_names.return_value = ["Лист1", "Лист2"]

        with mock.patch("endohelper.core.services.sheet_service.pick_sheet_engine", return_value=(engine, True)):
            data = load_sheet_selector_data(r"D:\tmp\data.xlsx")

        self.assertIsInstance(data, SheetSelectorData)
        self.assertEqual(data.names, ["Лист1", "Лист2"])
        self.assertTrue(data.is_excel)
        engine.list_sheet_names.assert_called_once_with(r"D:\tmp\data.xlsx")

    def test_load_sheet_selector_data_raises_for_empty_sheet_list(self):
        engine = mock.Mock()
        engine.list_sheet_names.return_value = []

        with mock.patch("endohelper.core.services.sheet_service.pick_sheet_engine", return_value=(engine, False)):
            with self.assertRaises(ValueError):
                load_sheet_selector_data(r"D:\tmp\data.ods")

    def test_pick_initial_sheet_name(self):
        self.assertEqual(
            pick_initial_sheet_name(["Лист1", "Лист2"], "Лист2"),
            "Лист2",
        )
        self.assertEqual(
            pick_initial_sheet_name(["Лист1", "Лист2"], "ЛистX"),
            "Лист1",
        )
        self.assertEqual(pick_initial_sheet_name([], "Лист1"), "")

    def test_resolve_sheet_selection_save(self):
        result = resolve_sheet_selection_save(
            names=["Лист1", "Лист2"],
            chosen_sheet_name=" Лист2 ",
            use_active_sheet=True,
            is_excel=True,
        )

        self.assertIsInstance(result, SheetSelectionResult)
        self.assertEqual(result.sheet_name, "Лист2")
        self.assertTrue(result.use_active_sheet)
        self.assertIn("Лист2", result.log_message)

    def test_resolve_sheet_selection_save_fallback_and_non_excel(self):
        result = resolve_sheet_selection_save(
            names=["Лист1", "Лист2"],
            chosen_sheet_name="ЛистX",
            use_active_sheet=True,
            is_excel=False,
        )

        self.assertEqual(result.sheet_name, "Лист1")
        self.assertFalse(result.use_active_sheet)

    def test_resolve_sheet_selection_save_raises_for_empty_names(self):
        with self.assertRaises(ValueError):
            resolve_sheet_selection_save(
                names=[],
                chosen_sheet_name="Лист1",
                use_active_sheet=False,
                is_excel=True,
            )

    def test_build_sheet_selector_ui_state_for_excel(self):
        state = build_sheet_selector_ui_state(is_excel=True, use_active_sheet=True)
        self.assertIsInstance(state, SheetSelectorUiState)
        self.assertTrue(state.show_active_checkbox)
        self.assertTrue(state.use_active_sheet)
        self.assertEqual(state.combobox_state, "disabled")

        state2 = build_sheet_selector_ui_state(is_excel=True, use_active_sheet=False)
        self.assertEqual(state2.combobox_state, "readonly")
        self.assertTrue(state2.show_active_checkbox)

    def test_build_sheet_selector_ui_state_for_non_excel(self):
        state = build_sheet_selector_ui_state(is_excel=False, use_active_sheet=True)
        self.assertFalse(state.show_active_checkbox)
        self.assertFalse(state.use_active_sheet)
        self.assertEqual(state.combobox_state, "readonly")


if __name__ == "__main__":
    unittest.main()

import os
import unittest
from unittest import mock

from endohelper.features import refresh_feature_map
from endohelper.engines.registry import (
    get_sheet_engine,
    get_template_engine,
    is_supported_sheet_extension,
    is_supported_template_extension,
    list_supported_sheet_extensions,
    list_supported_template_extensions,
    pick_sheet_engine,
    reset_registries,
)
from endohelper.engines.sheet_ods import OdsSheetEngine
from endohelper.engines.sheet_xlsx_openpyxl import XlsxSheetEngine
from endohelper.engines.template_odt_placeholders import OdtPlaceholderEngine

try:
    from endohelper.engines.template_word_com_placeholders import WordComPlaceholderEngine
except Exception:
    WordComPlaceholderEngine = None


class TestEngineRegistry(unittest.TestCase):
    def setUp(self):
        refresh_feature_map()
        reset_registries()

    def tearDown(self):
        refresh_feature_map()
        reset_registries()

    def test_pick_sheet_engine_for_xlsx(self):
        engine, is_excel = pick_sheet_engine(".xlsx")
        self.assertIsInstance(engine, XlsxSheetEngine)
        self.assertTrue(is_excel)

    def test_pick_sheet_engine_for_ods(self):
        engine, is_excel = pick_sheet_engine(r"D:\tmp\data.ods")
        self.assertIsInstance(engine, OdsSheetEngine)
        self.assertFalse(is_excel)

    def test_get_sheet_engine_unsupported(self):
        with self.assertRaises(ValueError):
            get_sheet_engine(".csv")

    def test_get_template_engine_for_odt(self):
        engine = get_template_engine(".odt")
        self.assertIsInstance(engine, OdtPlaceholderEngine)

    def test_get_template_engine_unsupported(self):
        with self.assertRaises(ValueError):
            get_template_engine(".txt")

    @unittest.skipIf(WordComPlaceholderEngine is None, "win32com/pythoncom not available")
    def test_get_template_engine_for_docx(self):
        engine = get_template_engine(".docx")
        self.assertIsInstance(engine, WordComPlaceholderEngine)

    def test_supported_extensions_lists(self):
        self.assertIn(".xlsx", list_supported_sheet_extensions())
        self.assertIn(".ods", list_supported_sheet_extensions())
        self.assertIn(".docx", list_supported_template_extensions())
        self.assertIn(".odt", list_supported_template_extensions())

    def test_supported_extension_predicates(self):
        self.assertTrue(is_supported_sheet_extension("data.xlsx"))
        self.assertTrue(is_supported_sheet_extension(".ods"))
        self.assertFalse(is_supported_sheet_extension(".csv"))

        self.assertTrue(is_supported_template_extension("tpl.docm"))
        self.assertTrue(is_supported_template_extension(".odt"))
        self.assertFalse(is_supported_template_extension(".txt"))

    def test_feature_flag_disables_ods_engine(self):
        with mock.patch.dict(os.environ, {"ENDOHELPER_FEATURES": "-engine_ods"}, clear=False):
            refresh_feature_map()
            reset_registries()
            self.assertFalse(is_supported_sheet_extension(".ods"))
            with self.assertRaises(ValueError):
                get_sheet_engine(".ods")

    def test_feature_flag_disables_word_engine(self):
        with mock.patch.dict(os.environ, {"ENDOHELPER_FEATURES": "-engine_word_com"}, clear=False):
            refresh_feature_map()
            reset_registries()
            self.assertFalse(is_supported_template_extension(".docx"))
            with self.assertRaises(ValueError):
                get_template_engine(".docx")


if __name__ == "__main__":
    unittest.main()

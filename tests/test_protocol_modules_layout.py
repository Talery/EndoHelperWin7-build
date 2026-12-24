import unittest

from endohelper.ui.protocol_modules_editor import ProtocolModulesEditorMixin


class _Dummy(ProtocolModulesEditorMixin):
    pass


class TestProtocolModulesLayout(unittest.TestCase):
    def test_regular_modules_use_four_rows_per_column(self):
        dummy = _Dummy()
        self.assertEqual(dummy._regular_module_column_index(0), 0)
        self.assertEqual(dummy._regular_module_column_index(3), 0)
        self.assertEqual(dummy._regular_module_column_index(4), 1)
        self.assertEqual(dummy._regular_module_column_index(7), 1)
        self.assertEqual(dummy._regular_module_column_index(8), 2)


if __name__ == "__main__":
    unittest.main()

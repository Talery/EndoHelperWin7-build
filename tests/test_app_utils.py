import os
import tempfile
import unittest
from unittest import mock

from endohelper.ui import app_utils


class TestAppUtils(unittest.TestCase):
    def test_normalize_path(self):
        self.assertEqual(app_utils.normalize_path(""), "")
        self.assertEqual(app_utils.normalize_path("  "), "")
        self.assertEqual(app_utils.normalize_path(" a\\b\\..\\c "), os.path.normpath("a\\b\\..\\c"))

    def test_split_name_and_protocol_num(self):
        fio, num = app_utils._split_name_and_protocol_num("Иванов Иван №12")
        self.assertEqual(fio, "Иванов Иван")
        self.assertEqual(num, "№12")

        fio, num = app_utils._split_name_and_protocol_num("Иванов Иван No12")
        self.assertEqual(fio, "Иванов Иван")
        self.assertEqual(num, "No12")

        fio, num = app_utils._split_name_and_protocol_num("Иванов Иван N12")
        self.assertEqual(fio, "Иванов Иван")
        self.assertEqual(num, "N12")

        fio, num = app_utils._split_name_and_protocol_num("Иванов Иван")
        self.assertEqual(fio, "Иванов Иван")
        self.assertEqual(num, "")

    def test_fio_to_initials(self):
        self.assertEqual(app_utils.fio_to_initials("Иванов Иван Иванович"), "И И И")
        self.assertEqual(app_utils.fio_to_initials(""), "")

    def test_display_name_with_folder(self):
        path = os.path.join(r"D:\Docs", "Иванов Иван №12.docx")
        self.assertEqual(app_utils.display_name_with_folder(path, shorten=False), "Иванов Иван №12 (D:\\Docs)")
        self.assertEqual(app_utils.display_name_with_folder(path, shorten=True), "И И №12 (D:\\Docs)")

    def test_table_headers_engine_for_ext(self):
        self.assertIsNone(app_utils._table_headers_engine_for_ext(".txt"))

    def test_get_table_headers(self):
        self.assertEqual(app_utils.get_table_headers("", None, False), [])
        self.assertEqual(app_utils.get_table_headers(r"D:\missing.xlsx", None, False), [])

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
            path = tmp.name
        try:
            fake_engine = mock.Mock()
            fake_engine.list_headers.return_value = ["A", "B"]
            with mock.patch("endohelper.ui.app_utils._table_headers_engine_for_ext", return_value=fake_engine):
                headers = app_utils.get_table_headers(path, "Sheet1", True)
            self.assertEqual(headers, ["A", "B"])
            fake_engine.list_headers.assert_called_once_with(path, "Sheet1", True)

            fake_engine = mock.Mock()
            fake_engine.list_headers.side_effect = RuntimeError("boom")
            with mock.patch("endohelper.ui.app_utils._table_headers_engine_for_ext", return_value=fake_engine):
                headers = app_utils.get_table_headers(path, "Sheet1", True)
            self.assertEqual(headers, [])
        finally:
            try:
                os.remove(path)
            except OSError:
                pass

    def test_setup_file_logger_singleton(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_file = os.path.join(tmp, "test.log")
            logger_name = "endohelper_test_logger"
            logger1 = app_utils.setup_file_logger(name=logger_name, log_file=log_file)
            logger2 = app_utils.setup_file_logger(name=logger_name, log_file=log_file)
            try:
                self.assertIs(logger1, logger2)
                self.assertEqual(len(logger1.handlers), 1)
            finally:
                for handler in list(logger1.handlers):
                    try:
                        handler.close()
                    except Exception:
                        pass
                    logger1.removeHandler(handler)

    def test_display_name_with_folder_keeps_single_digit_protocol_number(self):
        path = os.path.join(r"D:\output", "К И П №1.docx")
        self.assertEqual(app_utils.display_name_with_folder(path, shorten=True), "К И П №1 (D:\\output)")


if __name__ == "__main__":
    unittest.main()

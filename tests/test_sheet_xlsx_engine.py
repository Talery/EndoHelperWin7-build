import os
import tempfile
import unittest
import shutil


try:
    import openpyxl  # noqa: F401
    from endohelper.engines.sheet_xlsx_openpyxl import XlsxSheetEngine
    OPENPYXL_AVAILABLE = True
except Exception:
    OPENPYXL_AVAILABLE = False


def _create_xlsx(path, headers, rows):
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws.append(headers)
    for row in rows:
        ws.append(row)
    wb.save(path)
    wb.close()


class TestXlsxSheetEngine(unittest.TestCase):
    @unittest.skipIf(not OPENPYXL_AVAILABLE, "openpyxl not available")
    def test_list_headers_and_find_row(self):
        headers = ["ColA", "ColB", "ColC"]
        rows = [
            [1, "foo", "bar"],
            [2, "baz", "qux"],
        ]
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "test.xlsx")
            _create_xlsx(path, headers, rows)

            engine = XlsxSheetEngine()
            sheet_names = engine.list_sheet_names(path)
            self.assertIn("Sheet1", sheet_names)

            listed_headers = engine.list_headers(path, sheet_name="Sheet1", use_active_sheet=False)
            self.assertEqual(listed_headers, headers)

            row = engine.find_row_by_study_no(
                path=path,
                col_no="ColA",
                study_no="2",
                sheet_name="Sheet1",
                use_active_sheet=False,
            )
            self.assertEqual(row["ColB"], "baz")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    @unittest.skipIf(not OPENPYXL_AVAILABLE, "openpyxl not available")
    def test_find_row_errors_use_readable_messages(self):
        headers = ["ColA", "ColB"]
        rows = [[1, "foo"]]
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "test.xlsx")
            _create_xlsx(path, headers, rows)
            engine = XlsxSheetEngine()

            with self.assertRaisesRegex(ValueError, "Не указан № исследования"):
                engine.find_row_by_study_no(
                    path=path,
                    col_no="ColA",
                    study_no="",
                    sheet_name="Sheet1",
                    use_active_sheet=False,
                )

            with self.assertRaisesRegex(ValueError, "Нет колонки в Excel"):
                engine.find_row_by_study_no(
                    path=path,
                    col_no="MissingColumn",
                    study_no="1",
                    sheet_name="Sheet1",
                    use_active_sheet=False,
                )
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    @unittest.skipIf(not OPENPYXL_AVAILABLE, "openpyxl not available")
    def test_find_row_by_study_no_cell_errors_use_readable_messages(self):
        headers = ["ColA", "ColB"]
        rows = [[1, "foo"]]
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "test.xlsx")
            _create_xlsx(path, headers, rows)
            engine = XlsxSheetEngine()

            with self.assertRaisesRegex(ValueError, "Неверный индекс колонки"):
                engine.find_row_by_study_no_cell(
                    path=path,
                    col_idx=0,
                    start_row=2,
                    study_no="1",
                    sheet_name="Sheet1",
                    use_active_sheet=False,
                )
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()

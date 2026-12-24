import os
import tempfile
import unittest
import zipfile
from unittest import mock

import endohelper.engines.sheet_ods as sheet_ods_module
from endohelper.engines.sheet_ods import OdsSheetEngine


_ODS_CONTENT_XML = """<?xml version="1.0" encoding="UTF-8"?>
<office:document-content
    xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
    xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"
    xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    office:version="1.2">
  <office:body>
    <office:spreadsheet>
      <table:table table:name="Data">
        <table:table-row>
          <table:table-cell office:value-type="string"><text:p>ID</text:p></table:table-cell>
          <table:table-cell office:value-type="string"><text:p>Name</text:p></table:table-cell>
        </table:table-row>
        <table:table-row>
          <table:table-cell office:value-type="float" office:value="101"><text:p>101</text:p></table:table-cell>
          <table:table-cell office:value-type="string"><text:p>Alice</text:p></table:table-cell>
        </table:table-row>
        <table:table-row table:number-rows-repeated="2">
          <table:table-cell office:value-type="float" office:value="102"><text:p>102</text:p></table:table-cell>
          <table:table-cell office:value-type="string"><text:p>Bob</text:p></table:table-cell>
        </table:table-row>
      </table:table>
      <table:table table:name="Second">
        <table:table-row>
          <table:table-cell office:value-type="string"><text:p>X</text:p></table:table-cell>
        </table:table-row>
      </table:table>
    </office:spreadsheet>
  </office:body>
</office:document-content>
"""


def _create_ods(path: str, content_xml: str = _ODS_CONTENT_XML) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(
            "mimetype",
            "application/vnd.oasis.opendocument.spreadsheet",
            compress_type=zipfile.ZIP_STORED,
        )
        zf.writestr("content.xml", content_xml)


class TestOdsSheetEngineFallback(unittest.TestCase):
    def test_stdlib_fallback_list_names_and_headers(self):
        engine = OdsSheetEngine()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "data.ods")
            _create_ods(path)

            with mock.patch.object(
                OdsSheetEngine,
                "_require_ezodf",
                side_effect=sheet_ods_module._EzodfUnavailable("missing"),
            ):
                names = engine.list_sheet_names(path)
                headers = engine.list_headers(path, sheet_name="Data", use_active_sheet=False)
                header_row = engine.get_header_row(path, sheet_name="Data", use_active_sheet=False)

        self.assertEqual(names, ["Data", "Second"])
        self.assertEqual(headers, ["ID", "Name"])
        self.assertEqual(header_row, ["ID", "Name"])

    def test_stdlib_fallback_read_sheet_and_find_row(self):
        engine = OdsSheetEngine()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "data.ods")
            _create_ods(path)

            with mock.patch.object(
                OdsSheetEngine,
                "_require_ezodf",
                side_effect=sheet_ods_module._EzodfUnavailable("missing"),
            ):
                rows = engine.read_sheet(path, sheet_name="Data", use_active_sheet=False)
                with self.assertRaisesRegex(ValueError, "несколько исследований"):
                    engine.find_row_by_study_no_cell(path, 1, 2, "102", "Data", False)
                with self.assertRaisesRegex(ValueError, "отсутствует"):
                    engine.read_sheet(path, sheet_name="Removed", use_active_sheet=False)
                row_index, row_values = engine.find_row_by_study_no_cell(
                    path=path,
                    col_idx=1,
                    start_row=2,
                    study_no="101",
                    sheet_name="Data",
                    use_active_sheet=False,
                )

        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["ID"], 101)
        self.assertEqual(rows[0]["Name"], "Alice")
        self.assertEqual(rows[1]["ID"], 102)
        self.assertEqual(rows[1]["Name"], "Bob")
        self.assertEqual(row_index, 2)
        self.assertGreaterEqual(len(row_values), 2)
        self.assertEqual(row_values[1], "Alice")

    def test_stdlib_fallback_reports_missing_content_xml(self):
        engine = OdsSheetEngine()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "broken.ods")
            with zipfile.ZipFile(path, "w") as zf:
                zf.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet")

            with mock.patch.object(
                OdsSheetEngine,
                "_require_ezodf",
                side_effect=sheet_ods_module._EzodfUnavailable("missing"),
            ):
                with self.assertRaisesRegex(ValueError, "content.xml"):
                    engine.list_sheet_names(path)


if __name__ == "__main__":
    unittest.main()

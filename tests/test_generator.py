import os
import tempfile
import unittest
import importlib
import shutil

from endohelper.schema import COLUMN_DEFAULTS


def _try_import_generator():
    try:
        return importlib.import_module("endohelper.core.generator")
    except Exception:
        return None


GENERATOR = _try_import_generator()
OPENPYXL_AVAILABLE = GENERATOR is not None


def _create_xlsx(path, headers, rows):
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(headers)
    for row in rows:
        ws.append(row)
    wb.save(path)
    wb.close()


class TestGenerator(unittest.TestCase):
    @unittest.skipIf(GENERATOR is None, "openpyxl missing")
    def test_xlsx_requires_unique_study_on_selected_sheet_and_reloads_after_copy(self):
        from endohelper.engines.sheet_base import StudySelectionError
        from endohelper.engines.sheet_xlsx_openpyxl import XlsxSheetEngine

        engine = XlsxSheetEngine()
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "input.xlsx")
            _create_xlsx(path, ["ID", "Name"], [[7, "A"], ["7", "B"], [8, "C"]])
            stamp = os.stat(path).st_mtime_ns
            with self.assertRaises(StudySelectionError):
                engine.find_row_by_study_no(path, "ID", "8", "Absent", False)
            with self.assertRaises(StudySelectionError):
                engine.find_row_by_study_no(path, "ID", "7", None, False)
            with self.assertRaises(StudySelectionError):
                engine.find_row_by_study_no_cell(path, 1, 2, "7", None, False)
            self.assertEqual(engine.find_row_by_study_no(path, "ID", "8", None, False)["Name"], "C")
            _create_xlsx(path, ["ID", "Name"], [[7, "A"], ["7", "B"], [8, "D"]])
            os.utime(path, ns=(stamp, stamp))
            self.assertEqual(engine.find_row_by_study_no(path, "ID", "8", None, False)["Name"], "D")

    @unittest.skipIf(GENERATOR is None, "endohelper.core.generator not available (openpyxl missing)")
    def test_resolve_column_map(self):
        custom = {"study_no": "StudyNo", "doctor": "DoctorName"}
        col_map = GENERATOR._resolve_column_map(custom)
        self.assertEqual(col_map.no, "StudyNo")
        self.assertEqual(col_map.doctor, "DoctorName")
        # Ensure defaults are preserved.
        self.assertEqual(col_map.fio, COLUMN_DEFAULTS["fio"])

    @unittest.skipIf(GENERATOR is None, "endohelper.core.generator not available (openpyxl missing)")
    def test_match_study_no(self):
        self.assertTrue(GENERATOR._match_study_no(2, "2"))
        self.assertTrue(GENERATOR._match_study_no(2.0, "2"))
        self.assertFalse(GENERATOR._match_study_no("", "2"))

    @unittest.skipIf(GENERATOR is None, "endohelper.core.generator not available (openpyxl missing)")
    def test_resolve_column_cells(self):
        parsed = GENERATOR._resolve_column_cells(
            {
                "study_no": "B2",
                "device_no": "C3",
                "unknown_key": "A1",
            }
        )
        self.assertEqual(parsed["no"], (2, 2))
        self.assertEqual(parsed["device"], (3, 3))
        self.assertNotIn("unknown_key", parsed)

        with self.assertRaises(ValueError):
            GENERATOR._resolve_column_cells({"study_no": "ZZ"})

    @unittest.skipIf(not OPENPYXL_AVAILABLE, "openpyxl not available")
    def test_prepare_word_fields_xlsx(self):
        from endohelper.schema import DATE, STUDY_NO, DEVICE_NO, FIO, BIRTH_DATE, DEPARTMENT, DOCTOR, NURSE

        tmp = tempfile.mkdtemp()
        try:
            xlsx_path = os.path.join(tmp, "data.xlsx")
            template_path = os.path.join(tmp, "template.docx")
            # Create a dummy template file (only existence is required here).
            with open(template_path, "wb") as f:
                f.write(b"")

            headers = [DATE, STUDY_NO, DEVICE_NO, FIO, BIRTH_DATE, DEPARTMENT, DOCTOR, NURSE]
            rows = [
                ["2024-01-02", "10", "DEV1", "John Doe", "1990-05-06", "Dept", "Doc", "Nurse"],
            ]
            _create_xlsx(xlsx_path, headers, rows)

            fields, suggested = GENERATOR.prepare_word_fields(
                excel_path=xlsx_path,
                template_path=template_path,
                study_no="10",
                output_dir=tmp,
                ignore_empty=False,
                replacements=({"DEV1": "DEVX"}, {"Doc": "Doctor X"}, {"Nurse": "Nurse Y"}),
                protocol_texts={"EsophagusText": "E", "StomachText": "S", "DuodenumText": "D", "ConclusionText": "C"},
                sheet_name=None,
                use_active_sheet=True,
            )

            self.assertEqual(fields["DeviceNum"], "DEVX")
            self.assertEqual(fields["DoctorName"], "Doctor X")
            self.assertEqual(fields["NurseName"], "Nurse Y")
            self.assertEqual(fields["ProtocolNum"], "10")
            self.assertEqual(fields["EsophagusText"], "E")
            self.assertTrue(suggested.endswith(".docx"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    @unittest.skipIf(not OPENPYXL_AVAILABLE, "openpyxl not available")
    def test_prepare_word_fields_keeps_additional_protocol_placeholders(self):
        from endohelper.schema import DATE, STUDY_NO, DEVICE_NO, FIO, BIRTH_DATE, DEPARTMENT, DOCTOR, NURSE

        tmp = tempfile.mkdtemp()
        try:
            xlsx_path = os.path.join(tmp, "data.xlsx")
            template_path = os.path.join(tmp, "template.docx")
            with open(template_path, "wb") as f:
                f.write(b"")

            headers = [DATE, STUDY_NO, DEVICE_NO, FIO, BIRTH_DATE, DEPARTMENT, DOCTOR, NURSE]
            rows = [
                ["2024-01-02", "10", "DEV1", "John Doe", "1990-05-06", "Dept", "Doc", "Nurse"],
            ]
            _create_xlsx(xlsx_path, headers, rows)

            fields, _suggested = GENERATOR.prepare_word_fields(
                excel_path=xlsx_path,
                template_path=template_path,
                study_no="10",
                output_dir=tmp,
                ignore_empty=False,
                replacements=None,
                protocol_texts={
                    "EsophagusText": "E",
                    "StomachText": "S",
                    "DuodenumText": "D",
                    "ConclusionText": "C",
                    "RectumText": "R",
                    "ColonText": "COL",
                },
                sheet_name=None,
                use_active_sheet=True,
            )

            self.assertEqual(fields["EsophagusText"], "E")
            self.assertEqual(fields["RectumText"], "R")
            self.assertEqual(fields["ColonText"], "COL")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    @unittest.skipIf(not OPENPYXL_AVAILABLE, "openpyxl not available")
    def test_prepare_word_fields_xlsx_with_column_cells(self):
        from endohelper.schema import DATE, STUDY_NO, DEVICE_NO, FIO, BIRTH_DATE, DEPARTMENT, DOCTOR, NURSE

        tmp = tempfile.mkdtemp()
        try:
            xlsx_path = os.path.join(tmp, "data.xlsx")
            template_path = os.path.join(tmp, "template.docx")
            with open(template_path, "wb") as f:
                f.write(b"")

            headers = [DATE, STUDY_NO, DEVICE_NO, FIO, BIRTH_DATE, DEPARTMENT, DOCTOR, NURSE]
            rows = [
                ["2024-01-02", "10", "DEV1", "John Doe", "1990-05-06", "Dept", "Doc", "Nurse"],
            ]
            _create_xlsx(xlsx_path, headers, rows)

            fields, suggested = GENERATOR.prepare_word_fields(
                excel_path=xlsx_path,
                template_path=template_path,
                study_no="10",
                output_dir=tmp,
                ignore_empty=False,
                replacements=None,
                protocol_texts=None,
                sheet_name=None,
                use_active_sheet=True,
                column_cells={"study_no": "B2", "device_no": "C2"},
            )

            self.assertEqual(fields["ProtocolNum"], "10")
            self.assertEqual(fields["DeviceNum"], "DEV1")
            self.assertEqual(fields["PatientName"], "John Doe")
            self.assertTrue(suggested.endswith(".docx"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    @unittest.skipIf(GENERATOR is None, "endohelper.core.generator not available (openpyxl missing)")
    def test_output_ext_from_template_supported(self):
        self.assertEqual(GENERATOR._output_ext_from_template("template.docx"), ".docx")
        self.assertEqual(GENERATOR._output_ext_from_template("template.docm"), ".docm")
        self.assertEqual(GENERATOR._output_ext_from_template("template.dotx"), ".dotx")
        self.assertEqual(GENERATOR._output_ext_from_template("template.dotm"), ".dotm")
        self.assertEqual(GENERATOR._output_ext_from_template("template.odt"), ".odt")

    @unittest.skipIf(GENERATOR is None, "endohelper.core.generator not available (openpyxl missing)")
    def test_output_ext_from_template_fallback_for_doc_and_unknown(self):
        self.assertEqual(GENERATOR._output_ext_from_template("template.doc"), ".docx")
        self.assertEqual(GENERATOR._output_ext_from_template("template.txt"), ".docx")


if __name__ == "__main__":
    unittest.main()

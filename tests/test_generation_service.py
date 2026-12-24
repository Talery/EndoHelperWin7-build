import os
import tempfile
import unittest
from unittest import mock

from endohelper.core.services.generation_service import (
    GenerationRequest,
    build_generation_request,
    build_prepare_generation_log_lines,
    build_replacements_applied_log_lines,
    format_study_lookup_caption,
    list_study_numbers,
    lookup_study_row,
    parse_batch_study_numbers,
    resolve_generation_output_dir,
    resolve_save_dialog_initial_dir,
    prepare_generation,
    validate_generation_inputs,
)
from endohelper.core.models import StudyRow


class TestGenerationService(unittest.TestCase):
    def _make_files(self, tmp: str, template_ext: str = ".docx"):
        excel_path = os.path.join(tmp, "data.xlsx")
        template_path = os.path.join(tmp, f"template{template_ext}")
        with open(excel_path, "wb") as f:
            f.write(b"x")
        with open(template_path, "wb") as f:
            f.write(b"x")
        return excel_path, template_path

    def test_validate_generation_inputs_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            excel_path, template_path = self._make_files(tmp)
            validate_generation_inputs(excel_path, template_path, "123")

    def test_validate_generation_inputs_missing_excel(self):
        with self.assertRaisesRegex(ValueError, "Excel/ODS"):
            validate_generation_inputs("", "template.docx", "123")

    def test_prepare_generation_uses_suggested_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            excel_path, template_path = self._make_files(tmp)
            suggested_path = os.path.join(tmp, "Иванов И.И. №123.docx")

            req = GenerationRequest(
                excel_path=excel_path,
                template_path=template_path,
                study_no="123",
                output_dir=tmp,
                ignore_empty=False,
                protocol_texts={"EsophagusText": "ok"},
                sheet_name="Лист1",
                use_active_sheet=False,
                column_map={"study_no": "№ исследования"},
                column_cells={"study_no": "A5"},
            )

            with mock.patch(
                "endohelper.core.services.generation_service.prepare_word_fields",
                return_value=({"PatientName": "Иванов И.И.", "ProtocolNum": "123"}, suggested_path),
            ) as prepare_mock:
                result = prepare_generation(req)

            self.assertEqual(result.suggested_output_path, suggested_path)
            self.assertEqual(result.default_filename, os.path.basename(suggested_path))
            self.assertEqual(result.fields["ProtocolNum"], "123")
            prepare_mock.assert_called_once()

    def test_prepare_generation_builds_fallback_filename_from_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            excel_path, template_path = self._make_files(tmp, template_ext=".odt")
            req = GenerationRequest(
                excel_path=excel_path,
                template_path=template_path,
                study_no="77",
                output_dir=tmp,
                ignore_empty=True,
            )

            with mock.patch(
                "endohelper.core.services.generation_service.prepare_word_fields",
                return_value={"PatientName": "Петров П.П.", "ProtocolNum": "77"},
            ):
                result = prepare_generation(req)

            self.assertEqual(result.suggested_output_path, "")
            self.assertEqual(result.default_filename, "Петров П.П. №77.odt")

    def test_prepare_generation_fallback_filename_uses_docx_for_unsupported_template_ext(self):
        with tempfile.TemporaryDirectory() as tmp:
            excel_path, template_path = self._make_files(tmp, template_ext=".txt")
            req = GenerationRequest(
                excel_path=excel_path,
                template_path=template_path,
                study_no="77",
                output_dir=tmp,
                ignore_empty=True,
            )

            with mock.patch(
                "endohelper.core.services.generation_service.prepare_word_fields",
                return_value={"PatientName": "Петров П.П.", "ProtocolNum": "77"},
            ):
                result = prepare_generation(req)

            self.assertEqual(result.default_filename, "Петров П.П. №77.docx")

    def test_prepare_generation_raises_for_empty_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            excel_path, template_path = self._make_files(tmp)
            req = GenerationRequest(
                excel_path=excel_path,
                template_path=template_path,
                study_no="5",
                output_dir=tmp,
                ignore_empty=False,
            )

            with mock.patch("endohelper.core.services.generation_service.prepare_word_fields", return_value=({}, "x.docx")):
                with self.assertRaises(ValueError):
                    prepare_generation(req)

    def test_build_generation_request_normalizes_optional_values(self):
        req = build_generation_request(
            excel_path="e.xlsx",
            template_path="t.docx",
            study_no="1",
            output_dir=r"D:\out",
            ignore_empty=1,
            replacements=None,
            protocol_texts=None,
            sheet_name="  ",
            use_active_sheet=0,
            column_map=[],
            column_cells=None,
        )

        self.assertEqual(req.excel_path, "e.xlsx")
        self.assertEqual(req.protocol_texts, {})
        self.assertIsNone(req.sheet_name)
        self.assertFalse(req.use_active_sheet)
        self.assertIsNone(req.column_map)
        self.assertIsNone(req.column_cells)

    def test_build_prepare_generation_log_lines(self):
        lines = build_prepare_generation_log_lines(
            excel_path="e.xlsx",
            template_path="t.docx",
            study_no="15",
            sheet_name="Лист1",
            use_active_sheet=True,
        )
        self.assertIn("e.xlsx", lines[0])
        self.assertIn("t.docx", lines[1])
        self.assertNotIn("15", " ".join(lines))
        self.assertIn("Лист1", lines[2])

    def test_build_replacements_applied_log_lines(self):
        lines = build_replacements_applied_log_lines(
            {"DoctorName": "Doc", "NurseName": "Nur", "DeviceNum": "X1"}
        )
        self.assertIn("Doc", lines[0])
        self.assertIn("Nur", lines[1])
        self.assertIn("X1", lines[2])

    def test_resolve_save_dialog_initial_dir(self):
        is_dir = lambda p: p == r"D:\ok"
        self.assertEqual(
            resolve_save_dialog_initial_dir(r"D:\ok", r"D:\fallback", is_dir),
            r"D:\ok",
        )
        self.assertEqual(
            resolve_save_dialog_initial_dir(r"D:\missing", r"D:\fallback", is_dir),
            r"D:\fallback",
        )

    def test_resolve_generation_output_dir(self):
        is_dir = lambda p: p == r"D:\save"
        self.assertEqual(
            resolve_generation_output_dir(
                for_preview=True,
                preferred_dir=r"D:\save",
                temp_dir=r"C:\Temp",
                fallback_dir=r"D:\fallback",
                is_dir=is_dir,
            ),
            r"C:\Temp",
        )
        self.assertEqual(
            resolve_generation_output_dir(
                for_preview=False,
                preferred_dir=r"D:\save",
                temp_dir=r"C:\Temp",
                fallback_dir=r"D:\fallback",
                is_dir=is_dir,
            ),
            r"D:\save",
        )

    def test_lookup_study_row_calls_core_function(self):
        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            with open(excel_path, "wb") as f:
                f.write(b"x")
            row = StudyRow(
                date="01.01.2026",
                no="11",
                device="A1",
                fio="Иванов И.И.",
                birth="01.01.1970",
                address="г. Москва",
                dept="Эндоскопия",
                doctor="Врач",
                nurse="М/с",
            )
            with mock.patch("endohelper.core.services.generation_service.lookup_study_row_data", return_value=row) as lookup_mock:
                result = lookup_study_row(
                    excel_path=excel_path,
                    study_no="11",
                    sheet_name="Лист1",
                    use_active_sheet=True,
                    column_map={"study_no": "№ исследования"},
                    column_cells={"study_no": "A5"},
                )

        self.assertEqual(result.fio, "Иванов И.И.")
        lookup_mock.assert_called_once()

    def test_format_study_lookup_caption(self):
        row = StudyRow(
            date="01.01.2026",
            no="11",
            device="A1",
            fio="Иванов И.И.",
            birth="01.01.1970",
            address="г. Москва",
            dept="Эндоскопия",
            doctor="Врач",
            nurse="М/с",
        )
        caption = format_study_lookup_caption(row)
        self.assertIn("Иванов", caption)
        self.assertIn("01.01.1970", caption)
        self.assertNotIn("д.р.", caption)
        self.assertIn("Эндоскопия", caption)

    def test_list_study_numbers_reads_unique_values_from_mapped_column(self):
        engine = mock.Mock()
        engine.list_headers.return_value = ["№ исследования"]
        engine.read_sheet.return_value = [
            {"№ исследования": " 101 "},
            {"№ исследования": "102"},
            {"№ исследования": "101"},
            {"№ исследования": ""},
            {"other": "x"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            with open(excel_path, "wb") as f:
                f.write(b"x")

            with mock.patch("endohelper.core.services.generation_service.get_sheet_engine", return_value=engine):
                values = list_study_numbers(
                    excel_path,
                    sheet_name="Лист1",
                    use_active_sheet=True,
                    column_map={"study_no": "№ исследования"},
                )

        self.assertEqual(values, ["101", "102"])
        engine.read_sheet.assert_called_once()

    def test_parse_batch_study_numbers_supports_list_and_ranges(self):
        numbers = parse_batch_study_numbers("101, 102 105-107;109")
        self.assertEqual(numbers, ["101", "102", "105", "106", "107", "109"])

    def test_parse_batch_study_numbers_preserves_padding_and_deduplicates(self):
        numbers = parse_batch_study_numbers("001-003,002,3,003")
        self.assertEqual(numbers, ["001", "002", "003", "3"])

    def test_parse_batch_study_numbers_supports_descending_ranges(self):
        numbers = parse_batch_study_numbers("7-5")
        self.assertEqual(numbers, ["7", "6", "5"])

    def test_parse_batch_study_numbers_applies_limit(self):
        numbers = parse_batch_study_numbers("1-10", max_items=4)
        self.assertEqual(numbers, ["1", "2", "3", "4"])


if __name__ == "__main__":
    unittest.main()

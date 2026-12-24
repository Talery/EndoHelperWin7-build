from dataclasses import FrozenInstanceError
import importlib
import unittest

from endohelper.core.models import ColumnMap, GenerationRequest, GenerationResult, StudyRow


GENERATOR = None
try:
    GENERATOR = importlib.import_module("endohelper.core.generator")
except Exception:
    GENERATOR = None


class TestCoreModels(unittest.TestCase):
    def test_study_row_is_frozen(self):
        row = StudyRow(
            date="01.01.2026",
            no="1",
            device="DEV-1",
            fio="User",
            birth="01.01.2000",
            address="Addr",
            dept="Dept",
            doctor="Doc",
            nurse="Nurse",
        )
        self.assertEqual(row.no, "1")
        with self.assertRaises(FrozenInstanceError):
            row.no = "2"  # type: ignore[misc]

    def test_column_map_is_frozen(self):
        col_map = ColumnMap(
            date="Дата",
            no="№",
            device="№_аппарата",
            fio="ФИО",
            birth="Дата_рождения",
            address="Адрес",
            dept="Отделение",
            doctor="Врач",
            nurse="Медсестра",
        )
        self.assertEqual(col_map.fio, "ФИО")
        with self.assertRaises(FrozenInstanceError):
            col_map.fio = "X"  # type: ignore[misc]

    def test_generation_models_are_frozen(self):
        req = GenerationRequest(
            excel_path="e.xlsx",
            template_path="t.docx",
            study_no="1",
            output_dir="out",
            ignore_empty=False,
        )
        result = GenerationResult(fields={"ProtocolNum": "1"}, suggested_output_path="", default_filename="x.docx")

        with self.assertRaises(FrozenInstanceError):
            req.study_no = "2"  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError):
            result.default_filename = "y.docx"  # type: ignore[misc]

    @unittest.skipIf(GENERATOR is None, "endohelper.core.generator not available")
    def test_generation_models_keep_service_backwards_compat(self):
        from endohelper.core.services import generation_service

        self.assertIs(generation_service.GenerationRequest, GenerationRequest)
        self.assertIs(generation_service.GenerationResult, GenerationResult)

    @unittest.skipIf(GENERATOR is None, "endohelper.core.generator not available")
    def test_generator_returns_models_from_core_models_module(self):
        col_map = GENERATOR._resolve_column_map({"study_no": "StudyNo"})
        self.assertIsInstance(col_map, ColumnMap)

        study = GENERATOR._build_study_row(
            row={
                "Дата": "2026-01-01",
                "StudyNo": "5",
                "№_аппарата": "DEV",
                "ФИО": "User",
                "Дата_рождения": "2000-01-01",
                "Адрес": "Addr",
                "Отделение": "Dept",
                "Врач": "Doc",
                "Медсестра": "Nurse",
            },
            replacements=None,
            ignore_empty=False,
            col_map=ColumnMap(
                date="Дата",
                no="StudyNo",
                device="№_аппарата",
                fio="ФИО",
                birth="Дата_рождения",
                address="Адрес",
                dept="Отделение",
                doctor="Врач",
                nurse="Медсестра",
            ),
        )
        self.assertIsInstance(study, StudyRow)


if __name__ == "__main__":
    unittest.main()

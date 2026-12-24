import os
import tempfile
import unittest

import ezodf
import openpyxl

from endohelper.core.generator import lookup_study_row, prepare_word_fields
from endohelper.core.services.generation_service import list_study_numbers
from endohelper.engines.sheet_base import StudySelectionError
from endohelper.schema import COLUMN_DEFAULTS


HEADERS = [
    "М/с", "Дата\nрождения", "Ф.И.О. пациента", "номер исследования",
    "ВРАЧ-эндоскопист", "Дата исследования",
]
VALUES = ["Сестра", "1990-05-06", "Пациент", "17", "Доктор", "2026-01-02"]


class JournalColumnsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.template = os.path.join(self.folder, "template.docx")
        with open(self.template, "wb"):
            pass

    def journal(self, extra_headers=(), extra_values=()):
        path = os.path.join(self.folder, "journal.xlsx")
        book = openpyxl.Workbook()
        book.active.append(HEADERS + list(extra_headers))
        book.active.append(VALUES + list(extra_values))
        book.save(path)
        book.close()
        return path

    def test_six_columns_lookup_and_document(self):
        path = self.journal(["№ п/п", "Направивший врач"], ["3", "Другой"])
        row = lookup_study_row(path, "17", column_map=dict(COLUMN_DEFAULTS))
        self.assertEqual((row.date, row.birth), ("02.01.2026", "06.05.1990"))
        self.assertEqual((row.no, row.fio, row.doctor, row.nurse), ("17", "Пациент", "Доктор", "Сестра"))
        fields, _ = prepare_word_fields(path, self.template, "17", self.folder, True)
        self.assertEqual(fields["NurseName"], "Сестра")
        self.assertEqual(fields["DoctorName"], "Доктор")
        with self.assertRaisesRegex(ValueError, "аппарата"):
            prepare_word_fields(path, self.template, "17", self.folder, False)

    def test_device_number_uses_replacements_without_changing_study_number(self):
        for header in ("Аппарат", "№ апп.", "Эндоскоп", "Номер эндоскопа", "Аппарат №"):
            with self.subTest(header=header):
                path = self.journal([header, "Отделение"], [91, "А"])
                fields, _ = prepare_word_fields(
                    path, self.template, "17", self.folder, False,
                    replacements=({"91": "Эндоскоп 91"}, {}, {}),
                    column_map={"device_no": "№ аппарата"},
                )
                self.assertEqual(fields["DeviceNum"], "Эндоскоп 91")
                self.assertEqual(fields["ProtocolNum"], "17")

    def test_device_model_and_number_require_a_choice(self):
        path = self.journal(["Модель аппарата", "№ эндоскопа"], ["Модель А", 91])
        with self.assertRaisesRegex(StudySelectionError, "№ аппарата"):
            lookup_study_row(path, "17")
        row = lookup_study_row(path, "17", column_map={"device_no": "Модель аппарата"})
        self.assertEqual(row.device, "Модель А")

    def test_profile_defaults_and_manual_overrides(self):
        path = self.journal(["№ аппарата", "Отделение", "Исполнитель", "МС"], ["91", "А", "Врач 2", "МС 2"])
        mapping = {"doctor": "Исполнитель", "study_no": "№ исследования", "birth_date": "Дата рождения"}
        fields, _ = prepare_word_fields(
            path, self.template, "17", self.folder, False,
            column_map=mapping, column_cells={"nurse": "J2"},
        )
        self.assertEqual(fields["DoctorName"], "Врач 2")
        self.assertEqual(fields["NurseName"], "МС 2")
        self.assertEqual(fields["DeviceNum"], "91")
        self.assertEqual(mapping["study_no"], "№ исследования")

    def test_duplicate_headers_require_manual_choice(self):
        for second in ("М/с", "МС", "Медсестра"):
            with self.subTest(second=second):
                path = self.journal([second], ["МС 2"])
                with self.assertRaisesRegex(StudySelectionError, "Медсестра"):
                    lookup_study_row(path, "17")
                row = lookup_study_row(path, "17", column_cells={"nurse": "G2"})
                self.assertEqual(row.nurse, "МС 2")

    def test_manual_six_columns_keep_device_and_department(self):
        path = self.journal(["№ аппарата", "Отделение"], ["91", "А"])
        cells = {
            "nurse": "A2", "birth_date": "B2", "fio": "C2",
            "study_no": "D2", "doctor": "E2", "date": "F2",
        }
        row = lookup_study_row(path, "17", ignore_empty=False, column_cells=cells)
        self.assertEqual((row.device, row.dept), ("91", "А"))

    def test_header_cannot_supply_both_patient_and_doctor(self):
        with self.assertRaisesRegex(StudySelectionError, "ФИО, Врач"):
            lookup_study_row(self.journal(), "17", column_map={"doctor": "Ф.И.О. пациента"})

    def test_unknown_custom_header_is_not_replaced(self):
        with self.assertRaisesRegex(StudySelectionError, "Врач"):
            lookup_study_row(self.journal(), "17", column_map={"doctor": "Исполнитель"})

    def test_study_numbers_use_same_header(self):
        self.assertEqual(list_study_numbers(self.journal()), ["17"])
        path = self.journal(["№ исследования"], ["99"])
        self.assertEqual(list_study_numbers(path), [])
        with self.assertRaisesRegex(StudySelectionError, "№ исследования"):
            lookup_study_row(path, "17")
        row = lookup_study_row(path, "99", column_map={"study_no": "№ исследования"})
        self.assertEqual(row.no, "99")

    def test_duplicate_identical_numbers_are_not_suggested(self):
        path = self.journal(["номер исследования"], ["99"])
        self.assertEqual(list_study_numbers(path), [])

    def test_ods_selected_sheet(self):
        path = os.path.join(self.folder, "journal.ods")
        doc = ezodf.newdoc(doctype="ods", filename=path)
        doc.sheets += ezodf.Sheet("Другой", size=(2, 6))
        sheet = ezodf.Sheet("Журнал", size=(2, 6))
        doc.sheets += sheet
        for col, header in enumerate(["МС", "Д.Р.", "ФИО", "№ иссл.", "ФИО врача", "Дата"]):
            sheet[0, col].set_value(header)
            sheet[1, col].set_value(17 if col == 3 else VALUES[col])
        doc.save()
        self.assertEqual(list_study_numbers(path, sheet_name="Журнал"), ["17"])
        row = lookup_study_row(path, "17", sheet_name="Журнал", use_active_sheet=False)
        self.assertEqual((row.fio, row.doctor, row.nurse), ("Пациент", "Доктор", "Сестра"))

import contextlib
import os
import tempfile
import unittest
import zipfile
from unittest import mock
from xml.sax.saxutils import escape

from endohelper.core.generator import lookup_study_row, prepare_word_fields
import endohelper.engines.sheet_ods as sheet_ods
from endohelper.engines.sheet_base import StudySelectionError
from endohelper.schema import (
    BIRTH_DATE,
    DATE,
    DEPARTMENT,
    DEVICE_NO,
    DOCTOR,
    FIO,
    NURSE,
    STUDY_NO,
)

try:
    import ezodf
except ImportError:
    ezodf = None


_HEADERS = [
    DATE,
    STUDY_NO,
    DEVICE_NO,
    FIO,
    BIRTH_DATE,
    DEPARTMENT,
    DOCTOR,
    NURSE,
]


def _data_row(fio="Ivan", study_no="10"):
    return [
        "2024-01-02",
        study_no,
        "DEV1",
        fio,
        "1990-05-06",
        "Dept",
        "Doc",
        "Nurse",
    ]


def _data_rows(fio="Ivan", study_no="10"):
    return [_HEADERS, _data_row(fio, study_no)]


def _write_ods(path, sheets):
    tables = []
    for name, rows in sheets:
        row_xml = []
        for row in rows:
            cells = "".join(
                '<table:table-cell office:value-type="string"><text:p>{}</text:p>'
                "</table:table-cell>".format(escape(str(value)))
                for value in row
            )
            row_xml.append("<table:table-row>{}</table:table-row>".format(cells))
        tables.append(
            '<table:table table:name="{}">{}</table:table>'.format(
                escape(name), "".join(row_xml)
            )
        )
    content = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
        'office:version="1.2">'
        "<office:body><office:spreadsheet>{}</office:spreadsheet></office:body>"
        "</office:document-content>"
    ).format("".join(tables))
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet")
        zf.writestr("content.xml", content)


class _OdsLookupMixin:
    backend = None

    def setUp(self):
        self._stdlib_opener = None
        if self.backend != "stdlib":
            return
        require_patch = mock.patch.object(
            sheet_ods.OdsSheetEngine,
            "_require_ezodf",
            side_effect=sheet_ods._EzodfUnavailable("forced fallback"),
        )
        require_patch.start()
        self.addCleanup(require_patch.stop)
        opener_patch = mock.patch.object(
            sheet_ods, "_open_stdlib_ods", wraps=sheet_ods._open_stdlib_ods
        )
        self._stdlib_opener = opener_patch.start()
        self.addCleanup(opener_patch.stop)

    @contextlib.contextmanager
    def _count_opens(self):
        if self.backend == "ezodf":
            with mock.patch.object(ezodf, "opendoc", wraps=ezodf.opendoc) as opened:
                yield opened
            return
        self._stdlib_opener.reset_mock()
        yield self._stdlib_opener

    def _template(self, folder):
        path = os.path.join(folder, "template.docx")
        with open(path, "wb"):
            pass
        return path

    def _cell_modes(self):
        return (
            ("normal", {}, "DEV1"),
            (
                "partial_cells",
                {"column_cells": {"study_no": "B2", "device_no": "G2"}},
                "Doc",
            ),
        )

    def test_lookup_opens_once_per_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            for mode, kwargs, expected_device in self._cell_modes():
                with self.subTest(mode=mode):
                    path = os.path.join(tmp, "lookup_{}.ods".format(mode))
                    _write_ods(path, [("Data", _data_rows())])
                    with self._count_opens() as opened:
                        study = lookup_study_row(
                            path,
                            "10",
                            sheet_name="Data",
                            use_active_sheet=False,
                            **kwargs,
                        )
                    self.assertEqual(opened.call_count, 1)
                    self.assertEqual(study.fio, "Ivan")
                    self.assertEqual(study.device, expected_device)

    def test_prepare_opens_once_per_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            template = self._template(tmp)
            for mode, kwargs, expected_device in self._cell_modes():
                with self.subTest(mode=mode):
                    path = os.path.join(tmp, "prepare_{}.ods".format(mode))
                    _write_ods(path, [("Data", _data_rows())])
                    with self._count_opens() as opened:
                        fields, _suggested = prepare_word_fields(
                            path,
                            template,
                            "10",
                            tmp,
                            ignore_empty=True,
                            sheet_name="Data",
                            use_active_sheet=False,
                            **kwargs,
                        )
                    self.assertEqual(opened.call_count, 1)
                    self.assertEqual(fields["ProtocolNum"], "10")
                    self.assertEqual(fields["PatientName"], "Ivan")
                    self.assertEqual(fields["DeviceNum"], expected_device)

    def test_reloads_replaced_file_with_same_mtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "data.ods")
            _write_ods(path, [("Data", _data_rows(fio="Ivan"))])
            engine = sheet_ods.OdsSheetEngine()
            with mock.patch(
                "endohelper.core.generator._choose_sheet_engine", return_value=engine
            ):
                study = lookup_study_row(
                    path, "10", sheet_name="Data", use_active_sheet=False
                )
                self.assertEqual(study.fio, "Ivan")
                stat = os.stat(path)

                _write_ods(path, [("Data", _data_rows(fio="Pety"))])
                os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
                self.assertEqual(os.stat(path).st_mtime_ns, stat.st_mtime_ns)
                self.assertEqual(os.stat(path).st_size, stat.st_size)

                study = lookup_study_row(
                    path, "10", sheet_name="Data", use_active_sheet=False
                )
                self.assertEqual(study.fio, "Pety")

    def test_switches_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sheets.ods")
            _write_ods(
                path,
                [
                    ("Data", _data_rows(fio="Ivan")),
                    ("Other", _data_rows(fio="Pety")),
                ],
            )
            study = lookup_study_row(
                path, "10", sheet_name="Data", use_active_sheet=False
            )
            self.assertEqual(study.fio, "Ivan")
            study = lookup_study_row(
                path, "10", sheet_name="Other", use_active_sheet=False
            )
            self.assertEqual(study.fio, "Pety")

    def test_missing_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "missing_sheet.ods")
            _write_ods(path, [("Data", _data_rows())])
            with self.assertRaisesRegex(StudySelectionError, "отсутствует"):
                lookup_study_row(
                    path, "10", sheet_name="Absent", use_active_sheet=False
                )

    def test_duplicate_study(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = [_HEADERS, _data_row("Ivan"), _data_row("Pety")]
            for mode, kwargs, _expected_device in self._cell_modes():
                with self.subTest(mode=mode):
                    path = os.path.join(tmp, "duplicates_{}.ods".format(mode))
                    _write_ods(path, [("Data", rows)])
                    with self.assertRaisesRegex(
                        StudySelectionError, "несколько исследований"
                    ):
                        lookup_study_row(
                            path,
                            "10",
                            sheet_name="Data",
                            use_active_sheet=False,
                            **kwargs,
                        )


@unittest.skipIf(ezodf is None, "ezodf not available")
class TestOdsLookupEzodf(_OdsLookupMixin, unittest.TestCase):
    backend = "ezodf"


class TestOdsLookupFallback(_OdsLookupMixin, unittest.TestCase):
    backend = "stdlib"


if __name__ == "__main__":
    unittest.main()

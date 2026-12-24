"""Воспроизводимый замер поиска и подготовки полей ядра на синтетических XLSX/ODS."""
from __future__ import annotations

import json
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from endohelper.schema import (
    ADDRESS,
    BIRTH_DATE,
    DATE,
    DEPARTMENT,
    DEVICE_NO,
    DOCTOR,
    FIO,
    NURSE,
    STUDY_NO,
)


REPEATS = 5
ROW_COUNT = 200
TARGET_STUDY_NO = "137"
SHEET_NAME = "Sheet1"


def synthetic_headers() -> List[str]:
    return [DATE, STUDY_NO, DEVICE_NO, FIO, BIRTH_DATE, ADDRESS, DEPARTMENT, DOCTOR, NURSE]


def _synthetic_row(number: int) -> List[Any]:
    return [
        "2024-05-17",
        number,
        "Синтетический Аппарат {0}".format(number),
        "Синтетический Пациент {0}".format(number),
        "1980-03-21",
        "Синтетический Адрес {0}".format(number),
        "Синтетическое Отделение {0}".format(number),
        "Синтетический Врач {0}".format(number),
        "Синтетическая Медсестра {0}".format(number),
    ]


def synthetic_rows() -> List[List[Any]]:
    return [_synthetic_row(number) for number in range(1, ROW_COUNT + 1)]


def expected_target_fields() -> Dict[str, str]:
    row = _synthetic_row(int(TARGET_STUDY_NO))
    return {
        "PatientName": row[3],
        "BirthDate": "21.03.1980",
        "PatientAddress": row[5],
        "Address": row[5],
        "Department": row[6],
        "ProtocolNum": str(row[1]),
        "DeviceNum": row[2],
        "DoctorName": row[7],
        "NurseName": row[8],
        "Date": "17.05.2024",
    }


def write_synthetic_xlsx(path: str) -> None:
    import openpyxl

    wb = openpyxl.Workbook()
    try:
        ws = wb.active
        ws.title = SHEET_NAME
        ws.append(synthetic_headers())
        for row in synthetic_rows():
            ws.append(row)
        wb.save(path)
    finally:
        wb.close()


def write_synthetic_ods(path: str) -> None:
    import ezodf

    headers = synthetic_headers()
    rows = [headers] + synthetic_rows()
    doc = ezodf.newdoc(doctype="ods", filename=path)
    sheet = ezodf.Sheet(SHEET_NAME, size=(len(rows), len(headers)))
    doc.sheets += sheet
    for row_index, row in enumerate(rows):
        for col_index, value in enumerate(row):
            sheet[row_index, col_index].set_value(value)
    doc.save()


def create_synthetic_table(folder: str, extension: str) -> str:
    path = os.path.join(folder, "synthetic.{0}".format(extension))
    if extension == "xlsx":
        write_synthetic_xlsx(path)
    elif extension == "ods":
        write_synthetic_ods(path)
    else:
        raise ValueError("Неподдерживаемый формат синтетической таблицы")
    return path


def _check_study_row(study: Any) -> None:
    expected = expected_target_fields()
    actual = {
        "PatientName": study.fio,
        "BirthDate": study.birth,
        "PatientAddress": study.address,
        "Address": study.address,
        "Department": study.dept,
        "ProtocolNum": study.no,
        "DeviceNum": study.device,
        "DoctorName": study.doctor,
        "NurseName": study.nurse,
        "Date": study.date,
    }
    if actual != expected:
        raise AssertionError("Выбрана неверная синтетическая строка")


def _check_prepared_fields(result: Any, output_dir: str) -> None:
    fields, suggested_path = result
    expected = expected_target_fields()
    for key, value in expected.items():
        if fields.get(key) != value:
            raise AssertionError("Подготовлены поля неверной синтетической строки")
    if os.path.dirname(os.path.abspath(suggested_path)) != os.path.abspath(output_dir):
        raise AssertionError("Неверный каталог результата подготовки полей")


def measure(
    operation: Callable[[], Any],
    validator: Callable[[Any], None],
) -> Dict[str, float]:
    timings: List[float] = []
    for _ in range(REPEATS + 1):
        started = time.perf_counter()
        result = operation()
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        validator(result)
        timings.append(elapsed_ms)

    first = timings[0]
    rest = timings[1:]
    return {
        "first_ms": round(first, 3),
        "median_ms": round(statistics.median(rest), 3),
        "min_ms": round(min(rest), 3),
        "max_ms": round(max(rest), 3),
    }


def _run_scenario(tmp: str, extension: str, scenario: str) -> Dict[str, float]:
    folder = os.path.join(tmp, "{0}-{1}".format(extension, scenario))
    os.makedirs(folder)
    table_path = create_synthetic_table(folder, extension)
    template_path = os.path.join(folder, "template.docx")
    with open(template_path, "wb") as handle:
        handle.write(b"")
    output_dir = os.path.join(folder, "out")
    os.makedirs(output_dir)
    from endohelper.core.generator import lookup_study_row, prepare_word_fields

    if scenario == "search":
        return measure(
            lambda: lookup_study_row(
                excel_path=table_path,
                study_no=TARGET_STUDY_NO,
                ignore_empty=False,
                sheet_name=SHEET_NAME,
                use_active_sheet=False,
            ),
            _check_study_row,
        )
    return measure(
        lambda: prepare_word_fields(
            excel_path=table_path,
            template_path=template_path,
            study_no=TARGET_STUDY_NO,
            output_dir=output_dir,
            ignore_empty=False,
            protocol_texts=None,
            sheet_name=SHEET_NAME,
            use_active_sheet=False,
        ),
        lambda result: _check_prepared_fields(result, output_dir),
    )


def run_benchmark() -> Dict[str, Any]:
    results: Dict[str, Any] = {}
    with tempfile.TemporaryDirectory() as tmp:
        for extension in ("xlsx", "ods"):
            results[extension] = {
                "search": _run_scenario(tmp, extension, "search"),
                "prepare_fields": _run_scenario(tmp, extension, "prepare_fields"),
            }
    return {
        "rows": ROW_COUNT,
        "repeats": REPEATS,
        "results": results,
    }


def main() -> int:
    report = run_benchmark()
    print(json.dumps(report, ensure_ascii=True, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from endohelper.core.models import ColumnMap, StudyRow
from endohelper.engines.sheet_base import duplicate_study
from endohelper.engines.sheet_xlsx_openpyxl import XlsxSheetEngine
from endohelper.utils import apply_replacement, format_date_dd_mm_yyyy, is_blank
import endohelper.core.generator_runtime_cells as _cells


def normalize_number_like(value: Any) -> Any:
    try:
        if isinstance(value, float) and value.is_integer():
            return int(value)
    except Exception:
        pass
    return value


def clean_value(value: Any) -> str:
    if is_blank(value):
        return ""
    value = normalize_number_like(value)
    return str(value).strip()


def match_study_no(cell_value: Any, study_no: str) -> bool:
    if is_blank(cell_value):
        return False
    cell_value = normalize_number_like(cell_value)
    return str(cell_value).strip() == str(study_no).strip()


def get_row_by_study_no(rows: List[Dict[str, Any]], study_no: str, col_map: ColumnMap) -> Dict[str, Any]:
    if not study_no:
        raise ValueError("Не указан № исследования")

    match = None
    for row in rows:
        if match_study_no(row.get(col_map.no), study_no):
            if match is not None:
                raise duplicate_study(study_no)
            match = row
    if match is not None:
        return match

    raise ValueError(f"Не найдено исследование с № = {study_no}")


def apply_replacements(value: Any, mapping: Dict[str, str]) -> str:
    return apply_replacement(value, mapping or {})


def build_study_row(
    row: Dict[str, Any],
    replacements: Optional[Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]],
    ignore_empty: bool,
    col_map: ColumnMap,
    cell_overrides: Optional[Dict[str, Any]] = None,
) -> StudyRow:
    device_map: Dict[str, str] = {}
    doctor_map: Dict[str, str] = {}
    nurse_map: Dict[str, str] = {}
    if replacements:
        device_map, doctor_map, nurse_map = replacements

    cell_overrides = cell_overrides or {}

    def val(attr: str, header: str):
        if attr in cell_overrides:
            return cell_overrides.get(attr)
        return row.get(header)

    date_val = val("date", col_map.date)
    no_val = val("no", col_map.no)
    device_val = val("device", col_map.device)
    fio_val = val("fio", col_map.fio)
    birth_val = val("birth", col_map.birth)
    address_val = val("address", col_map.address)
    dept_val = val("dept", col_map.dept)
    doctor_val = val("doctor", col_map.doctor)
    nurse_val = val("nurse", col_map.nurse)

    date_str = format_date_dd_mm_yyyy(date_val)
    birth_str = format_date_dd_mm_yyyy(birth_val)

    no_str = clean_value(no_val)
    device_str_raw = clean_value(device_val)
    fio_str = clean_value(fio_val)
    address_str = clean_value(address_val)
    dept_str = clean_value(dept_val)
    doctor_str_raw = clean_value(doctor_val)
    nurse_str_raw = clean_value(nurse_val)

    device_str = apply_replacements(device_str_raw, device_map)
    doctor_str = apply_replacements(doctor_str_raw, doctor_map)
    nurse_str = apply_replacements(nurse_str_raw, nurse_map)

    if not ignore_empty:
        checks = {
            col_map.date: date_str,
            col_map.no: no_str,
            col_map.device: device_str,
            col_map.fio: fio_str,
            col_map.birth: birth_str,
            col_map.dept: dept_str,
            col_map.doctor: doctor_str,
            col_map.nurse: nurse_str,
        }
        for field_name, value in checks.items():
            if is_blank(value):
                raise ValueError(f"Пустое значение в поле {field_name}")

    return StudyRow(
        date=date_str,
        no=no_str,
        device=device_str,
        fio=fio_str,
        birth=birth_str,
        address=address_str,
        dept=dept_str,
        doctor=doctor_str,
        nurse=nurse_str,
    )


def resolve_row_with_cell_map(
    engine,
    excel_path: str,
    study_no: str,
    col_map: ColumnMap,
    cell_map: Dict[str, Tuple[int, int]],
    sheet_name: Optional[str],
    use_active_sheet: bool,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    row: Dict[str, Any] = {}
    cell_overrides: Dict[str, Any] = {}
    headers: List[str] = []

    if "no" in cell_map:
        search_col_idx, search_start_row = cell_map["no"]
    else:
        headers = _cells.get_header_row(engine, excel_path, sheet_name, use_active_sheet)
        if not headers or col_map.no not in headers:
            raise ValueError(
                "Не найдена колонка с №. Укажите ячейку начала столбца для № исследования."
            )
        search_col_idx = headers.index(col_map.no) + 1
        search_start_row = 2

    if not hasattr(engine, "find_row_by_study_no_cell"):
        raise ValueError("Движок не поддерживает поиск по ячейке.")

    row_index, row_values = engine.find_row_by_study_no_cell(
        excel_path,
        col_idx=search_col_idx,
        start_row=search_start_row,
        study_no=study_no,
        sheet_name=sheet_name,
        use_active_sheet=use_active_sheet,
    )

    cell_attrs = set(cell_map.keys())
    required_attrs = {"date", "no", "device", "fio", "birth", "dept", "doctor", "nurse"}
    if required_attrs - cell_attrs:
        if not headers:
            headers = _cells.get_header_row(engine, excel_path, sheet_name, use_active_sheet)
        _cells.validate_columns(headers, col_map, skip=cell_attrs)
        row = _cells.row_dict_from_values(headers, row_values)

    for attr, (col_idx, start_row) in cell_map.items():
        if row_index < start_row:
            cell_overrides[attr] = None
        else:
            cell_overrides[attr] = row_values[col_idx - 1] if col_idx - 1 < len(row_values) else None

    return row, cell_overrides


def resolve_row_default_mode(
    engine,
    excel_path: str,
    study_no: str,
    col_map: ColumnMap,
    sheet_name: Optional[str],
    use_active_sheet: bool,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    if isinstance(engine, XlsxSheetEngine) and hasattr(engine, "find_row_by_study_no"):
        row = engine.find_row_by_study_no(
            excel_path,
            col_no=col_map.no,
            study_no=study_no,
            sheet_name=sheet_name,
            use_active_sheet=use_active_sheet,
        )
        _cells.validate_columns(list(row.keys()), col_map)
        return row, {}

    rows = engine.read_sheet(excel_path, sheet_name=sheet_name, use_active_sheet=use_active_sheet)
    if not rows:
        raise ValueError("В таблице нет данных (кроме заголовков)")

    headers = _cells.get_headers_from_row_dicts(rows)
    _cells.validate_columns(headers, col_map)
    row = get_row_by_study_no(rows, study_no, col_map)
    return row, {}

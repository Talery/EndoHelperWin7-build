from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from endohelper.core.models import ColumnMap
from endohelper.engines.sheet_base import StudySelectionError
from endohelper.schema import COLUMN_DEFAULTS

_COL_KEY_TO_ATTR = {
    "date": "date",
    "study_no": "no",
    "device_no": "device",
    "fio": "fio",
    "birth_date": "birth",
    "address": "address",
    "department": "dept",
    "doctor": "doctor",
    "nurse": "nurse",
}

_CELL_REF_RE = re.compile(r"^\s*([A-Za-z]+)(\d+)\s*$")


def resolve_column_map(column_map: Optional[Dict[str, str]]) -> ColumnMap:
    merged = dict(COLUMN_DEFAULTS)
    for key, value in (column_map or {}).items():
        if key in merged and value:
            merged[key] = str(value).strip()
    return ColumnMap(
        date=merged["date"],
        no=merged["study_no"],
        device=merged["device_no"],
        fio=merged["fio"],
        birth=merged["birth_date"],
        address=merged["address"],
        dept=merged["department"],
        doctor=merged["doctor"],
        nurse=merged["nurse"],
    )


def col_letters_to_index(letters: str) -> int:
    idx = 0
    for ch in letters.upper():
        if not ("A" <= ch <= "Z"):
            return 0
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx


def parse_cell_ref(cell: str) -> Optional[Tuple[int, int]]:
    if not cell:
        return None
    match = _CELL_REF_RE.match(str(cell))
    if not match:
        return None
    col_letters, row_str = match.groups()
    col_idx = col_letters_to_index(col_letters)
    try:
        row_idx = int(row_str)
    except Exception:
        return None
    if col_idx < 1 or row_idx < 1:
        return None
    return col_idx, row_idx


def resolve_column_cells(column_cells: Optional[Dict[str, str]]) -> Dict[str, Tuple[int, int]]:
    out: Dict[str, Tuple[int, int]] = {}
    invalid: List[str] = []
    for key, cell in (column_cells or {}).items():
        attr = _COL_KEY_TO_ATTR.get(str(key).strip())
        if not attr:
            continue
        raw = str(cell).strip()
        if not raw:
            continue
        ref = parse_cell_ref(raw)
        if not ref:
            invalid.append(f"{key}={raw}")
            continue
        out[attr] = ref
    if invalid:
        raise ValueError("Неверный формат ячейки (пример: A5): " + ", ".join(invalid))
    return out


def get_header_row(engine, path: str, sheet_name: Optional[str], use_active_sheet: bool) -> List[str]:
    try:
        return engine.get_header_row(path, sheet_name, use_active_sheet)
    except StudySelectionError:
        raise
    except Exception:
        return []


def row_dict_from_values(headers: List[str], row_values: Iterable[Any]) -> Dict[str, Any]:
    row: Dict[str, Any] = {}
    values = tuple(row_values)
    for pos, header in enumerate(headers):
        if header:
            row[header] = values[pos] if pos < len(values) else None
    return row


def get_headers_from_row_dicts(rows: List[Dict[str, Any]]) -> List[str]:
    keys = set()
    for row in rows:
        for key in row.keys():
            if key is not None:
                keys.add(str(key).strip())
    return sorted([key for key in keys if key])


def validate_columns(headers: Iterable[str], col_map: ColumnMap, skip: Optional[Set[str]] = None) -> None:
    skip = skip or set()
    # Аппарат и отделение проверяются в resolve_journal_columns с учётом ignore_empty.
    required = []
    if "date" not in skip:
        required.append(col_map.date)
    if "no" not in skip:
        required.append(col_map.no)
    if "fio" not in skip:
        required.append(col_map.fio)
    if "birth" not in skip:
        required.append(col_map.birth)
    if "doctor" not in skip:
        required.append(col_map.doctor)
    if "nurse" not in skip:
        required.append(col_map.nurse)
    missing = [col for col in required if col not in headers]
    if missing:
        raise ValueError("Нет колонки в Excel/ODS: " + ", ".join(missing))

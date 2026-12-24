from __future__ import annotations

import os
from functools import lru_cache
from typing import Any, Callable, Dict, List, Optional, Tuple
from zipfile import ZipFile

from endohelper.engines.sheet_base import SheetEngine, duplicate_study, missing_sheet


_ERR_TABLE_NOT_FOUND = "Таблица не найдена: {path}"
_ERR_NO_HEADERS = "В таблице не найдены заголовки (первая строка пуста)"
_ERR_NO_STUDY_NO = "Не указан № исследования"
_ERR_NO_COLUMN = "Нет колонки в Excel: {col_no}"
_ERR_STUDY_NOT_FOUND = "Не найдено исследование с № = {study_no}"
_ERR_BAD_COLUMN_INDEX = "Неверный индекс колонки"


def preload_openpyxl() -> Callable[..., Any]:
    """Импортировать openpyxl и вернуть его load_workbook."""
    from openpyxl import load_workbook

    return load_workbook


def _open_wb_readonly(path: str):
    load_workbook = preload_openpyxl()

    # keep_links=False ускоряет чтение файлов с внешними ссылками.
    try:
        return load_workbook(path, data_only=True, read_only=True, keep_links=False)
    except TypeError:
        # Совместимость со старыми версиями openpyxl.
        return load_workbook(path, data_only=True, read_only=True)


def _pick_ws(wb, sheet_name: Optional[str], use_active_sheet: bool):
    if use_active_sheet:
        return wb.active
    if not sheet_name:
        return wb.worksheets[0]
    if sheet_name not in wb.sheetnames:
        raise missing_sheet(sheet_name)
    return wb[sheet_name]


def _fingerprint(path: str) -> tuple:
    stat = os.stat(path)
    # A copied workbook can retain its original timestamp and size.
    with ZipFile(path) as workbook:
        checksums = tuple((item.filename, item.CRC) for item in workbook.infolist())
    return stat.st_mtime_ns, stat.st_size, stat.st_ino, checksums


def _trim_row(row: tuple) -> tuple:
    # Preserve row numbers and internal blanks, skip trailing formatted empty cells.
    end = len(row)
    while end and row[end - 1] is None:
        end -= 1
    return row[:end]


@lru_cache(maxsize=1)
def _load_sheet_snapshot(path: str, fingerprint: tuple, sheet_name: str, use_active_sheet: bool):
    wb = _open_wb_readonly(path)
    try:
        ws = _pick_ws(wb, sheet_name, use_active_sheet)
        rows = tuple(
            _trim_row(row) for row in ws.iter_rows(min_row=1, values_only=True)
        )
        first = rows[0] if rows else ()
        headers = tuple(str(v).strip() if v is not None else "" for v in first)
    finally:
        wb.close()
    if fingerprint != _fingerprint(path):
        raise ValueError("Таблица изменилась во время чтения. Повторите поиск.")
    return headers, rows, {}


def _get_sheet_snapshot(path: str, sheet_name: Optional[str], use_active_sheet: bool):
    absolute = os.path.abspath(path)
    return _load_sheet_snapshot(absolute, _fingerprint(absolute), sheet_name or "", use_active_sheet)


def _unique_row(rows, indexes: dict, column: int, first: int, study_no: str):
    key = column, first
    index = indexes.get(key)
    if index is None:
        index = {}
        for position in range(first - 1, len(rows)):
            row = rows[position]
            if column >= len(row) or row[column] in (None, ""):
                continue
            cell = row[column]
            value = str(int(cell)) if isinstance(cell, float) and cell.is_integer() else str(cell).strip()
            index[value] = -1 if value in index else position
        # Publish only a complete index and bound memory when mappings change.
        indexes.clear()
        indexes[key] = index
    target = str(study_no).strip()
    position = index.get(target)
    if position is None:
        raise ValueError(_ERR_STUDY_NOT_FOUND.format(study_no=study_no))
    if position == -1:
        raise duplicate_study(target)
    return position + 1, rows[position]


class XlsxSheetEngine(SheetEngine):
    def list_sheet_names(self, path: str) -> List[str]:
        # Получить имена листов Excel.
        if not os.path.exists(path):
            return []
        wb = _open_wb_readonly(path)
        try:
            return [ws.title for ws in wb.worksheets]
        finally:
            wb.close()

    def list_headers(self, path: str, sheet_name: Optional[str], use_active_sheet: bool) -> List[str]:
        # Получить заголовки колонок из первой строки.
        if not os.path.exists(path):
            return []
        headers, _, _ = _get_sheet_snapshot(path, sheet_name, use_active_sheet)
        return [h for h in headers if h]

    def get_header_row(self, path: str, sheet_name: Optional[str], use_active_sheet: bool) -> List[str]:
        # Получить строку заголовков с сохранением позиций колонок.
        if not os.path.exists(path):
            return []
        headers, _, _ = _get_sheet_snapshot(path, sheet_name, use_active_sheet)
        return list(headers)

    def read_sheet(self, path: str, sheet_name: Optional[str], use_active_sheet: bool) -> List[Dict[str, Any]]:
        # Прочитать весь лист Excel в список словарей.
        if not os.path.exists(path):
            raise FileNotFoundError(_ERR_TABLE_NOT_FOUND.format(path=path))

        headers, all_rows, _ = _get_sheet_snapshot(path, sheet_name, use_active_sheet)
        if not headers:
            raise ValueError(_ERR_NO_HEADERS)
        if not any(headers):
            raise ValueError(_ERR_NO_HEADERS)

        rows: List[Dict[str, Any]] = []
        for row_vals in all_rows[1:]:
            row: Dict[str, Any] = {}
            empty = True
            for position, h in enumerate(headers):
                v = row_vals[position] if position < len(row_vals) else None
                if not h:
                    continue
                row[h] = v
                if v not in (None, ""):
                    empty = False
            if not empty:
                rows.append(row)

        return rows

    def find_row_by_study_no(
        self,
        path: str,
        col_no: str,
        study_no: str,
        sheet_name: Optional[str],
        use_active_sheet: bool,
    ) -> Dict[str, Any]:
        # Быстро найти одну строку по № исследования.
        if not os.path.exists(path):
            raise FileNotFoundError(_ERR_TABLE_NOT_FOUND.format(path=path))

        if not study_no:
            raise ValueError(_ERR_NO_STUDY_NO)

        headers, all_rows, indexes = _get_sheet_snapshot(path, sheet_name, use_active_sheet)
        if not headers:
            raise ValueError(_ERR_NO_HEADERS)
        if not any(headers):
            raise ValueError(_ERR_NO_HEADERS)

        try:
            idx_no = list(headers).index(col_no)
        except ValueError:
            raise ValueError(_ERR_NO_COLUMN.format(col_no=col_no))

        _, row = _unique_row(all_rows, indexes, idx_no, 2, study_no)
        return {key: row[pos] if pos < len(row) else None for pos, key in enumerate(headers) if key}

    def find_row_by_study_no_cell(
        self,
        path: str,
        col_idx: int,
        start_row: int,
        study_no: str,
        sheet_name: Optional[str],
        use_active_sheet: bool,
    ) -> Tuple[int, Tuple[Any, ...]]:
        # Найти строку по № исследования, используя индекс колонки и стартовую строку.
        if not os.path.exists(path):
            raise FileNotFoundError(_ERR_TABLE_NOT_FOUND.format(path=path))

        if not study_no:
            raise ValueError(_ERR_NO_STUDY_NO)

        if col_idx < 1:
            raise ValueError(_ERR_BAD_COLUMN_INDEX)

        if start_row < 1:
            start_row = 1

        _headers, all_rows, indexes = _get_sheet_snapshot(path, sheet_name, use_active_sheet)
        return _unique_row(all_rows, indexes, col_idx - 1, start_row, study_no)

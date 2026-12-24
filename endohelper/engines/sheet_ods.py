from __future__ import annotations

import copy
import os
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

from endohelper.engines.sheet_base import SheetEngine, duplicate_study, missing_sheet
from endohelper.engines.sheet_ods_stdlib import (
    _EzodfUnavailable,
    _MAX_HEADER_COLUMNS,
    _StdlibOdsDocument,
    _StdlibSheet,
    _cell_to_match_text,
    _coerce_header_row,
    _iter_rows_with_repeat,
    _open_stdlib_ods,
)


_ERR_TABLE_NOT_FOUND = "Таблица не найдена: {path}"
_ERR_NO_SHEETS = "В ODS нет листов"
_ERR_NO_HEADERS = "В ODS не найдены заголовки (первая строка пуста)"
_ERR_NO_STUDY_NO = "Не указан № исследования"
_ERR_BAD_COLUMN_INDEX = "Неверный индекс колонки"
_ERR_STUDY_NOT_FOUND = "Не найдено исследование с № = {study_no}"


class OdsSheetEngine(SheetEngine):
    def _create_lookup_view(self) -> "OdsSheetEngine":
        view = copy.copy(self)
        # Кэш документов живёт только в пределах одного вызова поиска:
        # представление локальное, исходный экземпляр и глобальное состояние не кэшируют.
        view._open_ezodf_document = lru_cache(maxsize=1)(self._open_ezodf_document)
        view._open_stdlib_document = lru_cache(maxsize=1)(self._open_stdlib_document)
        return view

    def _open_ezodf_document(self, path: str):
        ezodf = self._require_ezodf()
        return ezodf.opendoc(path)

    def _open_stdlib_document(self, path: str) -> _StdlibOdsDocument:
        return _open_stdlib_ods(path)

    def _require_ezodf(self):
        # Keep lazy import to avoid hard dependency for non-ODS flows.
        try:
            import ezodf  # type: ignore

            return ezodf
        except Exception as e:
            raise _EzodfUnavailable(
                "Для работы с .ods нужен пакет ezodf и его зависимость lxml. "
                "Установите их или используйте .xlsx/.xlsm."
            ) from e

    def _pick_ezodf_sheet(self, doc, sheet_name: Optional[str]):
        if sheet_name:
            try:
                return doc.sheets[sheet_name]
            except (KeyError, IndexError, ValueError):
                raise missing_sheet(sheet_name) from None
        return doc.sheets[0]

    def _pick_stdlib_sheet(self, doc: _StdlibOdsDocument, sheet_name: Optional[str]) -> _StdlibSheet:
        return doc.pick_sheet(sheet_name)

    def _list_sheet_names_stdlib(self, path: str) -> List[str]:
        doc = self._open_stdlib_document(path)
        return [sheet.name for sheet in doc.sheets]

    def _header_row_stdlib(self, path: str, sheet_name: Optional[str]) -> List[str]:
        doc = self._open_stdlib_document(path)
        if not doc.sheets:
            return []
        sheet = self._pick_stdlib_sheet(doc, sheet_name)
        for values, _repeat in _iter_rows_with_repeat(sheet.element, max_columns=_MAX_HEADER_COLUMNS):
            return _coerce_header_row(values)
        return []

    def _read_sheet_stdlib(self, path: str, sheet_name: Optional[str]) -> List[Dict[str, Any]]:
        doc = self._open_stdlib_document(path)
        if not doc.sheets:
            raise ValueError(_ERR_NO_SHEETS)
        sheet = self._pick_stdlib_sheet(doc, sheet_name)

        headers: Optional[List[str]] = None
        rows: List[Dict[str, Any]] = []
        for values, repeat in _iter_rows_with_repeat(sheet.element, max_columns=_MAX_HEADER_COLUMNS):
            if headers is None:
                headers = _coerce_header_row(values)
                if not any(headers):
                    raise ValueError(_ERR_NO_HEADERS)
                continue

            width = len(headers)
            row_values = values[:width]
            row_dict: Dict[str, Any] = {}
            empty = True
            for idx, header in enumerate(headers):
                if not header:
                    continue
                value = row_values[idx] if idx < len(row_values) else None
                row_dict[header] = value
                if value not in (None, ""):
                    empty = False
            if empty:
                continue
            for _ in range(repeat):
                rows.append(dict(row_dict))

        return rows

    def _find_row_by_study_no_cell_stdlib(
        self,
        path: str,
        col_idx: int,
        start_row: int,
        study_no: str,
        sheet_name: Optional[str],
    ) -> Tuple[int, Tuple[Any, ...]]:
        doc = self._open_stdlib_document(path)
        if not doc.sheets:
            raise ValueError(_ERR_NO_SHEETS)
        sheet = self._pick_stdlib_sheet(doc, sheet_name)

        target = str(study_no).strip()
        max_columns = max(col_idx, _MAX_HEADER_COLUMNS)
        match = None
        logical_row_index = 1
        for values, repeat in _iter_rows_with_repeat(sheet.element, max_columns=max_columns):
            block_last_row = logical_row_index + repeat - 1
            if block_last_row < start_row:
                logical_row_index += repeat
                continue

            cell = values[col_idx - 1] if col_idx - 1 < len(values) else None
            if cell not in (None, ""):
                if _cell_to_match_text(cell) == target:
                    first = max(start_row, logical_row_index)
                    if match is not None or block_last_row > first:
                        raise duplicate_study(target)
                    match = first, tuple(values)
            logical_row_index += repeat

        if match is not None:
            return match
        raise ValueError(_ERR_STUDY_NOT_FOUND.format(study_no=study_no))

    def list_sheet_names(self, path: str) -> List[str]:
        # Get ODS sheet names.
        if not os.path.exists(path):
            return []
        try:
            doc = self._open_ezodf_document(path)
            return [s.name for s in doc.sheets]
        except _EzodfUnavailable:
            return self._list_sheet_names_stdlib(path)

    def list_headers(self, path: str, sheet_name: Optional[str], use_active_sheet: bool) -> List[str]:
        # Get first-row headers without position gaps.
        if not os.path.exists(path):
            return []
        try:
            doc = self._open_ezodf_document(path)
            if not doc.sheets:
                return []
            sheet = self._pick_ezodf_sheet(doc, sheet_name)
            headers = [str(cell.value).strip() if cell.value else "" for cell in sheet.row(0)]
            return [h for h in headers if h]
        except _EzodfUnavailable:
            headers = self._header_row_stdlib(path, sheet_name)
            return [h for h in headers if h]

    def get_header_row(self, path: str, sheet_name: Optional[str], use_active_sheet: bool) -> List[str]:
        # Get first-row headers preserving column positions.
        if not os.path.exists(path):
            return []
        try:
            doc = self._open_ezodf_document(path)
            if not doc.sheets:
                return []
            sheet = self._pick_ezodf_sheet(doc, sheet_name)
            return [str(cell.value).strip() if cell.value else "" for cell in sheet.row(0)]
        except _EzodfUnavailable:
            return self._header_row_stdlib(path, sheet_name)

    def read_sheet(self, path: str, sheet_name: Optional[str], use_active_sheet: bool) -> List[Dict[str, Any]]:
        # Read ODS rows to list[dict]. use_active_sheet is ignored for ODS.
        if not os.path.exists(path):
            raise FileNotFoundError(_ERR_TABLE_NOT_FOUND.format(path=path))

        try:
            doc = self._open_ezodf_document(path)
            if not doc.sheets:
                raise ValueError(_ERR_NO_SHEETS)
            sheet = self._pick_ezodf_sheet(doc, sheet_name)

            headers = [str(cell.value).strip() if cell.value else "" for cell in sheet.row(0)]
            if not any(headers):
                raise ValueError(_ERR_NO_HEADERS)

            rows: List[Dict[str, Any]] = []
            for r in range(1, sheet.nrows()):
                row: Dict[str, Any] = {}
                empty = True
                for c, header in enumerate(headers):
                    if not header:
                        continue
                    value = sheet[r, c].value
                    row[header] = value
                    if value not in (None, ""):
                        empty = False
                if not empty:
                    rows.append(row)
            return rows
        except _EzodfUnavailable:
            return self._read_sheet_stdlib(path, sheet_name)

    def find_row_by_study_no_cell(
        self,
        path: str,
        col_idx: int,
        start_row: int,
        study_no: str,
        sheet_name: Optional[str],
        use_active_sheet: bool,
    ) -> Tuple[int, Tuple[Any, ...]]:
        # Find row by study number using explicit column index and start row.
        if not os.path.exists(path):
            raise FileNotFoundError(_ERR_TABLE_NOT_FOUND.format(path=path))
        if not study_no:
            raise ValueError(_ERR_NO_STUDY_NO)
        if col_idx < 1:
            raise ValueError(_ERR_BAD_COLUMN_INDEX)
        if start_row < 1:
            start_row = 1

        try:
            doc = self._open_ezodf_document(path)
            if not doc.sheets:
                raise ValueError(_ERR_NO_SHEETS)
            sheet = self._pick_ezodf_sheet(doc, sheet_name)
            target = str(study_no).strip()
            ncols = sheet.ncols()
            found = None
            for r in range(start_row - 1, sheet.nrows()):
                if col_idx - 1 >= ncols:
                    break
                cell = sheet[r, col_idx - 1].value
                if cell in (None, ""):
                    continue
                if _cell_to_match_text(cell) == target:
                    if found is not None:
                        raise duplicate_study(target)
                    found = r
            if found is not None:
                return found + 1, tuple(sheet[found, c].value for c in range(ncols))
            raise ValueError(_ERR_STUDY_NOT_FOUND.format(study_no=study_no))
        except _EzodfUnavailable:
            return self._find_row_by_study_no_cell_stdlib(
                path=path,
                col_idx=col_idx,
                start_row=start_row,
                study_no=study_no,
                sheet_name=sheet_name,
            )

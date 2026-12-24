from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

import endohelper.core.generator_runtime_cells as _cells
import endohelper.core.generator_runtime_prepare as _prepare
import endohelper.core.generator_runtime_rows as _rows
from endohelper.core.models import ColumnMap, StudyRow


def resolve_column_map(column_map: Optional[Dict[str, str]]) -> ColumnMap:
    return _cells.resolve_column_map(column_map)


def col_letters_to_index(letters: str) -> int:
    return _cells.col_letters_to_index(letters)


def parse_cell_ref(cell: str) -> Optional[Tuple[int, int]]:
    return _cells.parse_cell_ref(cell)


def resolve_column_cells(column_cells: Optional[Dict[str, str]]) -> Dict[str, Tuple[int, int]]:
    return _cells.resolve_column_cells(column_cells)


def get_header_row(engine, path: str, sheet_name: Optional[str], use_active_sheet: bool) -> List[str]:
    return _cells.get_header_row(engine, path, sheet_name, use_active_sheet)


def row_dict_from_values(headers: List[str], row_values: Iterable[Any]) -> Dict[str, Any]:
    return _cells.row_dict_from_values(headers, row_values)


def output_ext_from_template(template_path: str) -> str:
    return _prepare.output_ext_from_template(template_path)


def choose_sheet_engine(path: str):
    return _prepare.choose_sheet_engine(path)


def get_headers_from_row_dicts(rows: List[Dict[str, Any]]) -> List[str]:
    return _cells.get_headers_from_row_dicts(rows)


def validate_columns(headers: Iterable[str], col_map: ColumnMap, skip: Optional[Set[str]] = None) -> None:
    return _cells.validate_columns(headers, col_map, skip=skip)


def normalize_number_like(value: Any) -> Any:
    return _rows.normalize_number_like(value)


def clean_value(value: Any) -> str:
    return _rows.clean_value(value)


def match_study_no(cell_value: Any, study_no: str) -> bool:
    return _rows.match_study_no(cell_value, study_no)


def get_row_by_study_no(rows: List[Dict[str, Any]], study_no: str, col_map: ColumnMap) -> Dict[str, Any]:
    return _rows.get_row_by_study_no(rows, study_no, col_map)


def apply_replacements(value: Any, mapping: Dict[str, str]) -> str:
    return _rows.apply_replacements(value, mapping)


def build_study_row(
    row: Dict[str, Any],
    replacements: Optional[Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]],
    ignore_empty: bool,
    col_map: ColumnMap,
    cell_overrides: Optional[Dict[str, Any]] = None,
) -> StudyRow:
    return _rows.build_study_row(
        row=row,
        replacements=replacements,
        ignore_empty=ignore_empty,
        col_map=col_map,
        cell_overrides=cell_overrides,
    )


def build_word_fields(study: StudyRow, protocol_texts: Optional[Dict[str, str]]) -> Dict[str, str]:
    return _prepare.build_word_fields(study, protocol_texts)


def suggest_output_path(output_dir: str, template_path: str, fio: str, no: str) -> str:
    return _prepare.suggest_output_path(output_dir, template_path, fio, no)


def validate_prepare_inputs(excel_path: str, template_path: str, study_no: str) -> None:
    _prepare.validate_prepare_inputs(excel_path, template_path, study_no)


def validate_lookup_inputs(excel_path: str, study_no: str) -> None:
    _prepare.validate_lookup_inputs(excel_path, study_no)


def resolve_row_with_cell_map(
    engine,
    excel_path: str,
    study_no: str,
    col_map: ColumnMap,
    cell_map: Dict[str, Tuple[int, int]],
    sheet_name: Optional[str],
    use_active_sheet: bool,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    return _rows.resolve_row_with_cell_map(
        engine=engine,
        excel_path=excel_path,
        study_no=study_no,
        col_map=col_map,
        cell_map=cell_map,
        sheet_name=sheet_name,
        use_active_sheet=use_active_sheet,
    )


def resolve_row_default_mode(
    engine,
    excel_path: str,
    study_no: str,
    col_map: ColumnMap,
    sheet_name: Optional[str],
    use_active_sheet: bool,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    return _rows.resolve_row_default_mode(
        engine=engine,
        excel_path=excel_path,
        study_no=study_no,
        col_map=col_map,
        sheet_name=sheet_name,
        use_active_sheet=use_active_sheet,
    )

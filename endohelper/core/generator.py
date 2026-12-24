from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from endohelper.core import generator_runtime as _runtime
from endohelper.core.journal_columns import resolve_journal_columns
from endohelper.core.models import ColumnMap, StudyRow


def _resolve_column_map(column_map: Optional[Dict[str, str]]) -> ColumnMap:
    return _runtime.resolve_column_map(column_map)


def _col_letters_to_index(letters: str) -> int:
    return _runtime.col_letters_to_index(letters)


def _parse_cell_ref(cell: str) -> Optional[Tuple[int, int]]:
    return _runtime.parse_cell_ref(cell)


def _resolve_column_cells(column_cells: Optional[Dict[str, str]]) -> Dict[str, Tuple[int, int]]:
    return _runtime.resolve_column_cells(column_cells)


def _get_header_row(engine, path: str, sheet_name: Optional[str], use_active_sheet: bool) -> List[str]:
    return _runtime.get_header_row(engine, path, sheet_name, use_active_sheet)


def _row_dict_from_values(headers: List[str], row_values: Iterable[Any]) -> Dict[str, Any]:
    return _runtime.row_dict_from_values(headers, row_values)


def _output_ext_from_template(template_path: str) -> str:
    return _runtime.output_ext_from_template(template_path)


def _choose_sheet_engine(path: str):
    return _runtime.choose_sheet_engine(path)


def _get_headers_from_row_dicts(rows: List[Dict[str, Any]]) -> List[str]:
    return _runtime.get_headers_from_row_dicts(rows)


def _validate_columns(headers: Iterable[str], col_map: ColumnMap, skip: Optional[Set[str]] = None) -> None:
    return _runtime.validate_columns(headers, col_map, skip=skip)


def _normalize_number_like(value: Any) -> Any:
    return _runtime.normalize_number_like(value)


def _clean_value(value: Any) -> str:
    return _runtime.clean_value(value)


def _match_study_no(cell_value: Any, study_no: str) -> bool:
    return _runtime.match_study_no(cell_value, study_no)


def _get_row_by_study_no(rows: List[Dict[str, Any]], study_no: str, col_map: ColumnMap) -> Dict[str, Any]:
    return _runtime.get_row_by_study_no(rows, study_no, col_map)


def _apply_replacements(value: Any, mapping: Dict[str, str]) -> str:
    return _runtime.apply_replacements(value, mapping)


def _build_study_row(
    row: Dict[str, Any],
    replacements: Optional[Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]],
    ignore_empty: bool,
    col_map: ColumnMap,
    cell_overrides: Optional[Dict[str, Any]] = None,
) -> StudyRow:
    return _runtime.build_study_row(
        row=row,
        replacements=replacements,
        ignore_empty=ignore_empty,
        col_map=col_map,
        cell_overrides=cell_overrides,
    )


def _build_word_fields(study: StudyRow, protocol_texts: Optional[Dict[str, str]]) -> Dict[str, str]:
    return _runtime.build_word_fields(study, protocol_texts)


def _suggest_output_path(output_dir: str, template_path: str, fio: str, no: str) -> str:
    return _runtime.suggest_output_path(output_dir, template_path, fio, no)


def _validate_prepare_inputs(excel_path: str, template_path: str, study_no: str) -> None:
    return _runtime.validate_prepare_inputs(excel_path, template_path, study_no)


def _validate_lookup_inputs(excel_path: str, study_no: str) -> None:
    return _runtime.validate_lookup_inputs(excel_path, study_no)


def _resolve_row_with_cell_map(
    engine,
    excel_path: str,
    study_no: str,
    col_map: ColumnMap,
    cell_map: Dict[str, Tuple[int, int]],
    sheet_name: Optional[str],
    use_active_sheet: bool,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    return _runtime.resolve_row_with_cell_map(
        engine=engine,
        excel_path=excel_path,
        study_no=study_no,
        col_map=col_map,
        cell_map=cell_map,
        sheet_name=sheet_name,
        use_active_sheet=use_active_sheet,
    )


def _resolve_row_default_mode(
    engine,
    excel_path: str,
    study_no: str,
    col_map: ColumnMap,
    sheet_name: Optional[str],
    use_active_sheet: bool,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    return _runtime.resolve_row_default_mode(
        engine=engine,
        excel_path=excel_path,
        study_no=study_no,
        col_map=col_map,
        sheet_name=sheet_name,
        use_active_sheet=use_active_sheet,
    )


def lookup_study_row(
    excel_path: str,
    study_no: str,
    ignore_empty: bool = True,
    replacements: Optional[Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]] = None,
    sheet_name: Optional[str] = None,
    use_active_sheet: bool = True,
    column_map: Optional[Dict[str, str]] = None,
    column_cells: Optional[Dict[str, str]] = None,
) -> StudyRow:
    """
    Resolve one study row by study number without generating a document.
    """
    _validate_lookup_inputs(excel_path, study_no)

    engine = _choose_sheet_engine(excel_path)
    create_lookup_view = getattr(type(engine), "_create_lookup_view", None)
    if callable(create_lookup_view):
        engine = engine._create_lookup_view()
    cell_map = _resolve_column_cells(column_cells)
    headers = engine.list_headers(excel_path, sheet_name, use_active_sheet)
    mapping = resolve_journal_columns(headers, column_map, column_cells, ignore_empty)
    col_map = _resolve_column_map(mapping)

    if cell_map:
        row, cell_overrides = _resolve_row_with_cell_map(
            engine=engine,
            excel_path=excel_path,
            study_no=study_no,
            col_map=col_map,
            cell_map=cell_map,
            sheet_name=sheet_name,
            use_active_sheet=use_active_sheet,
        )
    else:
        row, cell_overrides = _resolve_row_default_mode(
            engine=engine,
            excel_path=excel_path,
            study_no=study_no,
            col_map=col_map,
            sheet_name=sheet_name,
            use_active_sheet=use_active_sheet,
        )

    return _build_study_row(
        row=row,
        replacements=replacements,
        ignore_empty=bool(ignore_empty),
        col_map=col_map,
        cell_overrides=cell_overrides,
    )


def prepare_word_fields(
    excel_path: str,
    template_path: str,
    study_no: str,
    output_dir: str,
    ignore_empty: bool,
    replacements: Optional[Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]] = None,
    protocol_texts: Optional[Dict[str, str]] = None,
    sheet_name: Optional[str] = None,
    use_active_sheet: bool = True,
    column_map: Optional[Dict[str, str]] = None,
    column_cells: Optional[Dict[str, str]] = None,
) -> Tuple[Dict[str, str], str]:
    _validate_prepare_inputs(excel_path, template_path, study_no)

    study = lookup_study_row(
        excel_path=excel_path,
        study_no=study_no,
        ignore_empty=ignore_empty,
        replacements=replacements,
        sheet_name=sheet_name,
        use_active_sheet=use_active_sheet,
        column_map=column_map,
        column_cells=column_cells,
    )
    word_fields = _build_word_fields(study, protocol_texts)
    suggested_out_path = _suggest_output_path(output_dir, template_path, study.fio, study.no)
    return word_fields, suggested_out_path

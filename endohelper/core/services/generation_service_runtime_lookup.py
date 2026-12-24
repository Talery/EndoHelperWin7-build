from __future__ import annotations

import os
from typing import Dict, List, Optional

from endohelper.core.generator_runtime import clean_value
from endohelper.core.journal_columns import match_columns
from endohelper.core.services.generation_service_runtime_prepare import _generation_service_module


def lookup_study_row(
    excel_path: str,
    study_no: str,
    *,
    sheet_name: Optional[str] = None,
    use_active_sheet: bool = False,
    column_map: Optional[Dict[str, str]] = None,
    column_cells: Optional[Dict[str, str]] = None,
):
    mod = _generation_service_module()
    if not excel_path:
        raise mod.ValidationError("Не выбран Excel/ODS файл.")
    if not os.path.exists(excel_path):
        raise FileNotFoundError(f"Таблица не найдена: {excel_path}")
    if not study_no:
        raise mod.ValidationError("Не указан № исследования.")

    return mod.lookup_study_row_data(
        excel_path=excel_path,
        study_no=study_no,
        ignore_empty=True,
        replacements=None,
        sheet_name=(sheet_name or "").strip() or None,
        use_active_sheet=bool(use_active_sheet),
        column_map=column_map if isinstance(column_map, dict) else None,
        column_cells=column_cells if isinstance(column_cells, dict) else None,
    )


def list_study_numbers(
    excel_path: str,
    *,
    sheet_name: Optional[str] = None,
    use_active_sheet: bool = False,
    column_map: Optional[Dict[str, str]] = None,
    limit: int = 5000,
) -> List[str]:
    mod = _generation_service_module()
    path = str(excel_path or "").strip()
    if not path or not os.path.exists(path):
        return []
    max_items = max(1, int(limit))

    try:
        engine = mod.get_sheet_engine(path)
        headers = engine.list_headers(path, (sheet_name or "").strip() or None, bool(use_active_sheet))
        matched, _ = match_columns(headers, column_map)
        no_header = matched.get("study_no")
        if not no_header:
            return []
        rows = engine.read_sheet(
            path,
            sheet_name=(sheet_name or "").strip() or None,
            use_active_sheet=bool(use_active_sheet),
        )
    except Exception:
        return []

    out: List[str] = []
    seen = set()
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        value = clean_value(row.get(no_header))
        if not value or value in seen:
            continue
        seen.add(value)
        out.append(value)
        if len(out) >= max_items:
            break
    return out


def format_study_lookup_caption(study) -> str:
    mod = _generation_service_module()
    if not isinstance(study, mod.StudyRow):
        return "Пациент: —"
    fio = (study.fio or "").strip()
    birth = (study.birth or "").strip()
    dept = (study.dept or "").strip()

    if not fio:
        return "Пациент: —"

    parts = [f"Пациент: {fio}"]
    if birth:
        parts.append(birth)
    if dept:
        parts.append(dept)
    return " | ".join(parts)

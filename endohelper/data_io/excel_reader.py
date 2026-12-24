from __future__ import annotations

import importlib
import os
import warnings
from typing import Any, Dict

from openpyxl import load_workbook

from endohelper.schema import REQUIRED_COLUMNS, STUDY_NO


LEGACY_WARNING = (
    "data_io.excel_reader is a legacy pandas-based reader. "
    "Use engines.sheet_xlsx_openpyxl.XlsxSheetEngine instead."
)


def _load_pandas():
    try:
        return importlib.import_module("pandas")
    except Exception as exc:
        raise RuntimeError(
            "Legacy reader requires pandas. Install pandas or switch to the active sheet engine flow."
        ) from exc


def read_excel(excel_path: str):
    # Legacy helper: reads active sheet via pandas/openpyxl.
    warnings.warn(LEGACY_WARNING, DeprecationWarning, stacklevel=2)

    if not os.path.exists(excel_path):
        raise FileNotFoundError(f"Таблица не найдена: {excel_path}")

    pd = _load_pandas()

    wb = load_workbook(excel_path, read_only=True, data_only=True)
    try:
        sheet_name = wb.active.title
    finally:
        wb.close()

    return pd.read_excel(excel_path, sheet_name=sheet_name, engine="openpyxl")


def validate_columns(df) -> None:
    # Legacy helper: validates required schema headers.
    cols = set(str(c) for c in getattr(df, "columns", []))
    for need in REQUIRED_COLUMNS:
        if need not in cols:
            raise ValueError(need)


def get_row_by_study_no(df, study_no: str) -> Dict[str, Any]:
    # Legacy helper: finds first row where df[STUDY_NO] == study_no.
    columns = getattr(df, "columns", [])
    if STUDY_NO not in columns:
        raise ValueError(STUDY_NO)

    target = str(study_no).strip()
    if not target:
        raise ValueError("empty study_no")

    series = df[STUDY_NO].astype(str).str.strip()
    matches = df[series == target]
    if matches.empty:
        # Excel may store study number as float like "1.0".
        try:
            target2 = str(int(float(target)))
            matches = df[series == target2]
        except Exception:
            pass

    if matches.empty:
        raise KeyError(target)

    row = matches.iloc[0]
    return {str(k): row[k] for k in columns}

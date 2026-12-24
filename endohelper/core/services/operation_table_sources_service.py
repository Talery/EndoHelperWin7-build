from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Tuple

MAX_OPERATION_TABLE_SOURCES = 3


@dataclass(frozen=True)
class OperationTableSource:
    id: str
    title: str
    excel_path: str
    sheet_name: str
    use_active_sheet: bool
    column_mapping: Dict[str, str]
    column_start_cells: Dict[str, str]


def _clean_text(value: Any) -> str:
    return str(value or "").strip()


def _clean_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    raw = _clean_text(value).lower()
    if raw in {"1", "true", "yes", "y", "on"}:
        return True
    if raw in {"0", "false", "no", "n", "off"}:
        return False
    return bool(value)


def _normalize_id(value: Any, *, fallback: str) -> str:
    raw = _clean_text(value)
    return raw or fallback


def _normalize_title(value: Any, *, fallback: str) -> str:
    raw = _clean_text(value)
    return raw or fallback


def _normalize_str_map(value: Any) -> Dict[str, str]:
    if not isinstance(value, Mapping):
        return {}
    out: Dict[str, str] = {}
    for raw_key, raw_value in value.items():
        key = _clean_text(raw_key)
        val = _clean_text(raw_value)
        if key and val:
            out[key] = val
    return out


def _normalize_cell_map(value: Any) -> Dict[str, str]:
    if not isinstance(value, Mapping):
        return {}
    out: Dict[str, str] = {}
    for raw_key, raw_value in value.items():
        key = _clean_text(raw_key)
        val = _clean_text(raw_value).upper()
        if key and val:
            out[key] = val
    return out


def _normalize_source(raw: Any, index: int) -> OperationTableSource | None:
    if isinstance(raw, OperationTableSource):
        return OperationTableSource(
            id=_clean_text(raw.id) or f"source_{index + 1}",
            title=_clean_text(raw.title) or _clean_text(raw.id) or f"Источник {index + 1}",
            excel_path=_clean_text(raw.excel_path),
            sheet_name=_clean_text(raw.sheet_name),
            use_active_sheet=bool(raw.use_active_sheet),
            column_mapping=_normalize_str_map(raw.column_mapping),
            column_start_cells=_normalize_cell_map(raw.column_start_cells),
        )
    if not isinstance(raw, Mapping):
        return None

    fallback_id = f"source_{index + 1}"
    fallback_title = f"Источник {index + 1}"
    source_id = _normalize_id(raw.get("id"), fallback=fallback_id)
    title = _normalize_title(raw.get("title"), fallback=source_id or fallback_title)
    return OperationTableSource(
        id=source_id,
        title=title,
        excel_path=_clean_text(raw.get("excel_path")),
        sheet_name=_clean_text(raw.get("sheet_name")),
        use_active_sheet=_clean_bool(raw.get("use_active_sheet")),
        column_mapping=_normalize_str_map(raw.get("column_mapping")),
        column_start_cells=_normalize_cell_map(raw.get("column_start_cells")),
    )


def normalize_operation_table_sources(payload: Any) -> Tuple[List[OperationTableSource], str]:
    raw_default = ""
    raw_items: Any = payload
    if isinstance(payload, Mapping):
        raw_default = _clean_text(payload.get("operation_default_table_source_id"))
        if "operation_table_sources" in payload:
            raw_items = payload.get("operation_table_sources")
        elif "items" in payload:
            raw_items = payload.get("items")
            raw_default = raw_default or _clean_text(payload.get("default_id"))
    if not isinstance(raw_items, Iterable) or isinstance(raw_items, (str, bytes, Mapping)):
        raw_items = []

    items: List[OperationTableSource] = []
    used_ids = set()
    for index, row in enumerate(raw_items):
        normalized = _normalize_source(row, index=index)
        if normalized is None:
            continue
        source_id = normalized.id
        if source_id.casefold() in used_ids:
            continue
        used_ids.add(source_id.casefold())
        items.append(normalized)
        if len(items) >= MAX_OPERATION_TABLE_SOURCES:
            break

    default_id = _clean_text(raw_default)
    if default_id and default_id.casefold() not in used_ids:
        default_id = ""
    if not default_id and items:
        default_id = items[0].id
    return items, default_id


def operation_table_sources_to_payload(
    sources: List[OperationTableSource],
    default_id: str,
) -> Dict[str, Any]:
    cleaned, normalized_default = normalize_operation_table_sources(
        {
            "operation_table_sources": list(sources or []),
            "operation_default_table_source_id": default_id,
        }
    )
    return {
        "operation_table_sources": [
            {
                "id": item.id,
                "title": item.title,
                "excel_path": item.excel_path,
                "sheet_name": item.sheet_name,
                "use_active_sheet": bool(item.use_active_sheet),
                "column_mapping": dict(item.column_mapping or {}),
                "column_start_cells": dict(item.column_start_cells or {}),
            }
            for item in cleaned
        ],
        "operation_default_table_source_id": normalized_default,
    }


def resolve_operation_table_source(
    base_table_source_id: Any,
    sources: Any,
    fallback_legacy_source: Any,
) -> OperationTableSource:
    normalized_sources, default_id = normalize_operation_table_sources(
        {
            "operation_table_sources": sources,
            "operation_default_table_source_id": "",
        }
    )
    by_id = {item.id.casefold(): item for item in normalized_sources}
    requested_id = _clean_text(base_table_source_id)
    if requested_id and requested_id.casefold() in by_id:
        return by_id[requested_id.casefold()]

    if not requested_id and default_id and default_id.casefold() in by_id:
        return by_id[default_id.casefold()]
    if normalized_sources:
        return normalized_sources[0]

    fallback = _normalize_source(fallback_legacy_source, index=0)
    if fallback is None:
        raise ValueError("Не удалось определить источник таблицы для операции.")
    if not fallback.id:
        fallback = OperationTableSource(
            id="legacy",
            title=fallback.title or "Текущая таблица",
            excel_path=fallback.excel_path,
            sheet_name=fallback.sheet_name,
            use_active_sheet=fallback.use_active_sheet,
            column_mapping=fallback.column_mapping,
            column_start_cells=fallback.column_start_cells,
        )
    return fallback

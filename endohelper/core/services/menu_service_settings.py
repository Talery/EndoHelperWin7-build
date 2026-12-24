from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

from endohelper.core.services.conclusion_order_service import sanitize_priority_map
from endohelper.core.services.hotkeys_service import normalize_hotkeys_map
from endohelper.core.services.operation_table_sources_service import operation_table_sources_to_payload
from endohelper.schema import COLUMN_KEYS


@dataclass(frozen=True)
class ColumnMappingDialogData:
    headers: List[str]
    current_mapping: Dict[str, Any]
    current_cells: Dict[str, Any]
    info_message: Optional[str]


def _as_dict(value: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def build_settings_payload(
    excel_path: str,
    template_path: str,
    consent_template_path: str,
    texts_dir: str,
    default_save_dir: str,
    study_no: str,
    ignore_empty: bool,
    auto_conclusion: bool,
    conclusion_dragdrop_enabled: bool,
    shorten_fio_in_logs: bool,
    show_base_esophagus: bool,
    show_base_stomach: bool,
    show_base_duodenum: bool,
    sheet_name: str,
    use_active_sheet: bool,
    conclusion_item_priority: Optional[Dict[str, Any]],
    column_mapping: Optional[Dict[str, Any]],
    column_start_cells: Optional[Dict[str, Any]],
    hotkeys_map: Optional[Dict[str, Any]],
    normalize_path: Callable[[str], str],
    operation_table_sources: Optional[List[Dict[str, Any]]] = None,
    operation_default_table_source_id: str = "",
    window_geometry: str = "",
) -> Dict[str, Any]:
    operation_sources_payload = operation_table_sources_to_payload(
        operation_table_sources or [],
        operation_default_table_source_id,
    )
    return {
        "excel_path": normalize_path(excel_path),
        "template_path": normalize_path(template_path),
        "consent_template_path": normalize_path(consent_template_path),
        "texts_dir": normalize_path(texts_dir),
        "default_save_dir": normalize_path(default_save_dir),
        "window_geometry": (window_geometry or "").strip(),
        "ignore_empty": bool(ignore_empty),
        "auto_conclusion": bool(auto_conclusion),
        "conclusion_dragdrop_enabled": bool(conclusion_dragdrop_enabled),
        "shorten_fio_in_logs": bool(shorten_fio_in_logs),
        "show_base_esophagus": bool(show_base_esophagus),
        "show_base_stomach": bool(show_base_stomach),
        "show_base_duodenum": bool(show_base_duodenum),
        "sheet_name": (sheet_name or "").strip(),
        "use_active_sheet": bool(use_active_sheet),
        "conclusion_item_priority": sanitize_priority_map(conclusion_item_priority),
        "column_mapping": _as_dict(column_mapping),
        "column_start_cells": _as_dict(column_start_cells),
        "hotkeys_map": normalize_hotkeys_map(hotkeys_map),
        "operation_table_sources": operation_sources_payload["operation_table_sources"],
        "operation_default_table_source_id": operation_sources_payload["operation_default_table_source_id"],
    }


def format_shorten_logs_state_message(shorten_enabled: bool) -> str:
    state = "включено" if bool(shorten_enabled) else "выключено"
    return f"Сокращение ФИО в логах: {state}"


def _section_titles_merged(section_titles: Optional[Dict[str, Any]]) -> Dict[str, str]:
    names = {
        "esophagus": "Пищевод",
        "stomach": "Желудок",
        "duodenum": "ДПК",
    }
    raw = section_titles if isinstance(section_titles, dict) else {}
    for key in ("esophagus", "stomach", "duodenum"):
        title = str(raw.get(key, "")).strip()
        if title:
            names[key] = title
    return names


def format_base_section_state_message(
    section: str,
    is_shown: bool,
    section_titles: Optional[Dict[str, Any]] = None,
) -> str:
    names = _section_titles_merged(section_titles)
    label = names.get(section, section)
    state = "показана" if bool(is_shown) else "скрыта"
    return f'Строка "База" ({label}): {state}'


def build_current_paths_log_lines(
    excel_path: str,
    template_path: str,
    consent_template_path: str,
    sheet_name: str,
    use_active_sheet: bool,
    texts_dir: str,
    default_save_dir: str,
    shorten_fio_in_logs: bool,
    show_base_esophagus: bool,
    show_base_stomach: bool,
    show_base_duodenum: bool,
    section_titles: Optional[Dict[str, Any]] = None,
) -> List[str]:
    names = _section_titles_merged(section_titles)
    return [
        f"Таблица: {excel_path or '(не выбрана)'}",
        f"Шаблон: {template_path or '(не выбран)'}",
        f"Шаблон согласия: {consent_template_path or '(не выбран)'}",
        f"Лист таблицы: {(sheet_name or '').strip() or '(не выбран)'}",
        f"Excel активный лист: {'да' if bool(use_active_sheet) else 'нет (по имени)'}",
        f"Папка txt: {texts_dir or '(не выбрана)'}",
        f"Папка сохранения по умолчанию: {default_save_dir or '(не выбрана)'}",
        f"Сокращать ФИО в логах: {'да' if bool(shorten_fio_in_logs) else 'нет'}",
        'Показывать "База": '
        f"{names['esophagus']}={'да' if bool(show_base_esophagus) else 'нет'}, "
        f"{names['stomach']}={'да' if bool(show_base_stomach) else 'нет'}, "
        f"{names['duodenum']}={'да' if bool(show_base_duodenum) else 'нет'}",
    ]


def build_column_mapping_dialog_data(
    table_path: str,
    sheet_name: str,
    use_active_sheet: bool,
    current_mapping: Optional[Dict[str, Any]],
    current_cells: Optional[Dict[str, Any]],
    path_exists: Callable[[str], bool],
    get_table_headers: Callable[[str, Optional[str], bool], List[str]],
) -> ColumnMappingDialogData:
    table = (table_path or "").strip()
    headers: List[str] = []
    info_message: Optional[str] = None

    if table and path_exists(table):
        sheet = (sheet_name or "").strip() or None
        raw_headers = get_table_headers(table, sheet, bool(use_active_sheet))
        headers = [
            str(h).strip()
            for h in (raw_headers or [])
            if h is not None and str(h).strip()
        ]
    else:
        info_message = "Таблица не выбрана - можно ввести названия колонок вручную."

    return ColumnMappingDialogData(
        headers=headers,
        current_mapping=_as_dict(current_mapping),
        current_cells=_as_dict(current_cells),
        info_message=info_message,
    )


def _normalize_column_mapping(value: Optional[Dict[str, Any]]) -> Dict[str, str]:
    data = _as_dict(value)
    result: Dict[str, str] = {}
    for key in COLUMN_KEYS:
        raw = data.get(key, "")
        if raw is None:
            continue
        text = str(raw).strip()
        if text:
            result[key] = text
    return result


def _normalize_column_cells(value: Optional[Dict[str, Any]]) -> Dict[str, str]:
    data = _as_dict(value)
    result: Dict[str, str] = {}
    for key in COLUMN_KEYS:
        raw = data.get(key, "")
        if raw is None:
            continue
        text = str(raw).strip().upper()
        if text:
            result[key] = text
    return result


def resolve_column_mapping_save(
    current_cells: Optional[Dict[str, Any]],
    new_mapping: Optional[Dict[str, Any]],
    new_cells: Optional[Dict[str, Any]],
) -> Tuple[Dict[str, str], Dict[str, str]]:
    mapping = _normalize_column_mapping(new_mapping)
    if isinstance(new_cells, dict):
        cells = _normalize_column_cells(new_cells)
    else:
        cells = _normalize_column_cells(current_cells)
    return mapping, cells

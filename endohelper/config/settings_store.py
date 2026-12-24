import json
import logging
import os
import re
from typing import Any, Dict, Mapping, Optional

from endohelper.config.atomic_io import atomic_write_json
from endohelper.core.services.hotkeys_service import normalize_hotkeys_map
from endohelper.core.services.operation_table_sources_service import operation_table_sources_to_payload

SETTINGS_FILE = "settings.json"

_STRING_FIELDS = (
    "excel_path",
    "template_path",
    "consent_template_path",
    "texts_dir",
    "default_save_dir",
    "window_geometry",
    "sheet_name",
)

_BOOL_FIELDS = (
    "ignore_empty",
    "auto_conclusion",
    "conclusion_dragdrop_enabled",
    "shorten_fio_in_logs",
    "show_base_esophagus",
    "show_base_stomach",
    "show_base_duodenum",
    "use_active_sheet",
)

_TRUE_VALUES = {"1", "true", "yes", "y", "on"}
_FALSE_VALUES = {"0", "false", "no", "n", "off"}
_TRAILING_PUNCT_RE = re.compile(r"[.!?]+$")
_LOGGER = logging.getLogger(__name__)


def _normalize_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _normalize_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in _TRUE_VALUES:
            return True
        if normalized in _FALSE_VALUES:
            return False
    return bool(value)


def _normalize_str_map(value: Any) -> Dict[str, str]:
    if not isinstance(value, Mapping):
        return {}
    result: Dict[str, str] = {}
    for raw_key, raw_value in value.items():
        key = _normalize_text(raw_key)
        val = _normalize_text(raw_value)
        if key and val:
            result[key] = val
    return result


def _normalize_cell_map(value: Any) -> Dict[str, str]:
    if not isinstance(value, Mapping):
        return {}
    result: Dict[str, str] = {}
    for raw_key, raw_value in value.items():
        key = _normalize_text(raw_key)
        val = _normalize_text(raw_value).upper()
        if key and val:
            result[key] = val
    return result


def _normalize_conclusion_priority_map(value: Any) -> Dict[str, int]:
    if not isinstance(value, Mapping):
        return {}
    result: Dict[str, int] = {}
    for raw_key, raw_rank in value.items():
        key = _normalize_text(raw_key).casefold()
        key = _TRAILING_PUNCT_RE.sub("", key).strip()
        if not key:
            continue
        try:
            rank = int(raw_rank)
        except Exception:
            continue
        if rank < 0:
            continue
        result[key] = rank
    return result


def normalize_settings(data: Any) -> Dict[str, Any]:
    if not isinstance(data, Mapping):
        return {}

    raw = dict(data)
    normalized = dict(raw)
    normalized.pop("last_study_no", None)

    for key in _STRING_FIELDS:
        if key in raw:
            normalized[key] = _normalize_text(raw.get(key))

    for key in _BOOL_FIELDS:
        if key in raw:
            normalized[key] = _normalize_bool(raw.get(key))

    if "column_mapping" in raw:
        normalized["column_mapping"] = _normalize_str_map(raw.get("column_mapping"))
    if "column_start_cells" in raw:
        normalized["column_start_cells"] = _normalize_cell_map(raw.get("column_start_cells"))
    if "conclusion_item_priority" in raw:
        normalized["conclusion_item_priority"] = _normalize_conclusion_priority_map(raw.get("conclusion_item_priority"))
    if "hotkeys_map" in raw:
        normalized["hotkeys_map"] = normalize_hotkeys_map(raw.get("hotkeys_map"))
    if "operation_table_sources" in raw or "operation_default_table_source_id" in raw:
        payload = operation_table_sources_to_payload(
            raw.get("operation_table_sources", []),
            raw.get("operation_default_table_source_id", ""),
        )
        normalized["operation_table_sources"] = payload["operation_table_sources"]
        normalized["operation_default_table_source_id"] = payload["operation_default_table_source_id"]

    return normalized


def load_settings(path: Optional[str] = None) -> Dict[str, Any]:
    target = path or SETTINGS_FILE
    if not os.path.exists(target):
        return {}
    try:
        with open(target, "r", encoding="utf-8") as f:
            data = json.load(f)
        return normalize_settings(data)
    except Exception:
        return {}


def save_settings(
    data: Dict[str, Any],
    path: Optional[str] = None,
    *,
    raise_on_error: bool = False,
) -> bool:
    target = path or SETTINGS_FILE
    payload = normalize_settings(data)
    try:
        atomic_write_json(target, payload, ensure_ascii=False, indent=2)
        return True
    except Exception:
        _LOGGER.exception("Failed to persist settings: %s", target)
        if raise_on_error:
            raise
        return False

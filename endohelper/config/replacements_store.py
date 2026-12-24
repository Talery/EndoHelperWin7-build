import json
import logging
import os
from typing import Any, Dict, Mapping, Optional, Tuple

from endohelper.config.atomic_io import atomic_write_json

REPLACEMENTS_FILE = "replacements.json"
_REPLACEMENT_KEYS = ("device", "doctor", "nurse")
_LOGGER = logging.getLogger(__name__)


def _normalize_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _normalize_map(value: Any) -> Dict[str, str]:
    if not isinstance(value, Mapping):
        return {}

    result: Dict[str, str] = {}
    for raw_key, raw_value in value.items():
        key = _normalize_text(raw_key)
        if not key:
            continue
        val = _normalize_text(raw_value)
        result[key] = val
    return result


def normalize_replacements_payload(data: Any) -> Dict[str, Dict[str, str]]:
    raw = dict(data) if isinstance(data, Mapping) else {}
    return {
        key: _normalize_map(raw.get(key))
        for key in _REPLACEMENT_KEYS
    }


def load_replacements_payload(path: Optional[str] = None) -> Dict[str, Dict[str, str]]:
    target = path or REPLACEMENTS_FILE
    if not os.path.exists(target):
        return normalize_replacements_payload({})

    try:
        with open(target, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return normalize_replacements_payload({})

    return normalize_replacements_payload(data)


def load_replacements(path: Optional[str] = None) -> Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]:
    payload = load_replacements_payload(path)
    return payload["device"], payload["doctor"], payload["nurse"]


def save_replacements(
    device_map: Dict[str, str],
    doctor_map: Dict[str, str],
    nurse_map: Dict[str, str],
    path: Optional[str] = None,
    *,
    raise_on_error: bool = False,
) -> bool:
    target = path or REPLACEMENTS_FILE
    payload = normalize_replacements_payload(
        {
            "device": device_map,
            "doctor": doctor_map,
            "nurse": nurse_map,
        }
    )

    try:
        atomic_write_json(target, payload, ensure_ascii=False, indent=2)
        return True
    except Exception:
        _LOGGER.exception("Failed to persist replacements: %s", target)
        if raise_on_error:
            raise
        return False

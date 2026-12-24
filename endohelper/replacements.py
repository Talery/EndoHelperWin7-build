from __future__ import annotations

import warnings
from typing import Dict

from endohelper.config.replacements_store import load_replacements_payload


LEGACY_WARNING = (
    "replacements.py is legacy. Use endohelper.config.replacements_store + replacements.json instead."
)

# Backward-compatible globals for old imports.
DEVICE_REPLACEMENTS: Dict[str, str] = {}
DOCTOR_REPLACEMENTS: Dict[str, str] = {}
NURSE_REPLACEMENTS: Dict[str, str] = {}


def _as_dict(value) -> Dict[str, str]:
    return value if isinstance(value, dict) else {}


def load_legacy_replacements(path: str = "replacements.json") -> Dict[str, Dict[str, str]]:
    warnings.warn(LEGACY_WARNING, DeprecationWarning, stacklevel=2)

    raw = load_replacements_payload(path)
    return {
        "device": dict(_as_dict(raw.get("device"))),
        "doctor": dict(_as_dict(raw.get("doctor"))),
        "nurse": dict(_as_dict(raw.get("nurse"))),
    }


def refresh_legacy_constants(path: str = "replacements.json") -> None:
    data = load_legacy_replacements(path)

    global DEVICE_REPLACEMENTS, DOCTOR_REPLACEMENTS, NURSE_REPLACEMENTS
    DEVICE_REPLACEMENTS = data["device"]
    DOCTOR_REPLACEMENTS = data["doctor"]
    NURSE_REPLACEMENTS = data["nurse"]

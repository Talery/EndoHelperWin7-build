from __future__ import annotations

import logging
import os
from typing import Dict

LOGGER = logging.getLogger(__name__)

ENV_FEATURES = "ENDOHELPER_FEATURES"

FEATURES: Dict[str, bool] = {
    "engine_word_com": True,
    "engine_odt": True,
    "engine_ods": True,
    "profile_gastroscopy": True,
    "profile_colonoscopy": True,
    "profile_bronchoscopy": True,
    "profile_operation": True,
    "bundle_import_export": True,
    "protocol_editor": True,
    "conclusion_dragdrop": True,
    "hotkeys": True,
    "word_preview_process": False,
}

_CACHED_MAP: Dict[str, bool] | None = None


def _parse_env_flags(raw: str) -> Dict[str, bool]:
    result: Dict[str, bool] = {}
    for token in str(raw or "").split(","):
        item = token.strip()
        if not item:
            continue
        sign = item[0]
        if sign not in ("+", "-"):
            LOGGER.warning("[features] source=env ignored_token=%s", item)
            continue
        name = item[1:].strip().lower()
        if not name:
            continue
        result[name] = sign == "+"
    return result


def _build_feature_map() -> Dict[str, bool]:
    merged = {str(k): bool(v) for k, v in FEATURES.items()}
    raw = os.environ.get(ENV_FEATURES, "")
    if raw.strip():
        overrides = _parse_env_flags(raw)
        merged.update(overrides)
        LOGGER.info(
            "[features] source=env enabled=%s disabled=%s",
            sorted([key for key, value in merged.items() if value]),
            sorted([key for key, value in merged.items() if not value]),
        )
    else:
        LOGGER.info(
            "[features] source=default enabled=%s disabled=%s",
            sorted([key for key, value in merged.items() if value]),
            sorted([key for key, value in merged.items() if not value]),
        )
    return merged


def refresh_feature_map() -> Dict[str, bool]:
    global _CACHED_MAP
    _CACHED_MAP = _build_feature_map()
    return dict(_CACHED_MAP)


def get_feature_map() -> Dict[str, bool]:
    global _CACHED_MAP
    if _CACHED_MAP is None:
        _CACHED_MAP = _build_feature_map()
    return dict(_CACHED_MAP)


def is_enabled(feature: str) -> bool:
    key = str(feature or "").strip().lower()
    if not key:
        return False
    current = get_feature_map()
    return bool(current.get(key, False))


import json
import os
from typing import Any, Dict, Optional

from endohelper.config.atomic_io import atomic_write_json
from endohelper.core.services.profile_service import DEFAULT_PROFILE_ID, normalize_profile_id

PROFILE_STATE_FILE = "profile_state.json"
_ACTIVE_PROFILE_KEY = "active_profile"


def _normalize_payload(data: Any) -> Dict[str, str]:
    raw = dict(data) if isinstance(data, dict) else {}
    return {
        _ACTIVE_PROFILE_KEY: normalize_profile_id(raw.get(_ACTIVE_PROFILE_KEY, DEFAULT_PROFILE_ID)),
    }


def load_active_profile(path: Optional[str] = None) -> str:
    target = path or PROFILE_STATE_FILE
    if not os.path.exists(target):
        return DEFAULT_PROFILE_ID
    try:
        with open(target, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return DEFAULT_PROFILE_ID
    return _normalize_payload(data).get(_ACTIVE_PROFILE_KEY, DEFAULT_PROFILE_ID)


def save_active_profile(profile_id: str, path: Optional[str] = None) -> str:
    target = path or PROFILE_STATE_FILE
    payload = _normalize_payload({_ACTIVE_PROFILE_KEY: profile_id})
    try:
        atomic_write_json(target, payload, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return payload[_ACTIVE_PROFILE_KEY]

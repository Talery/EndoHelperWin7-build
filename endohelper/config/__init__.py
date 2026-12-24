"""Config namespace for package-first migration."""

from endohelper.config.replacements_store import (
    REPLACEMENTS_FILE,
    load_replacements,
    load_replacements_payload,
    normalize_replacements_payload,
    save_replacements,
)
from endohelper.config.profile_store import (
    PROFILE_STATE_FILE,
    load_active_profile,
    save_active_profile,
)
from endohelper.config.settings_store import (
    SETTINGS_FILE,
    load_settings,
    normalize_settings,
    save_settings,
)

__all__ = [
    "SETTINGS_FILE",
    "REPLACEMENTS_FILE",
    "load_settings",
    "save_settings",
    "normalize_settings",
    "load_replacements",
    "save_replacements",
    "load_replacements_payload",
    "normalize_replacements_payload",
    "PROFILE_STATE_FILE",
    "load_active_profile",
    "save_active_profile",
]

from __future__ import annotations

import json
import os
import shutil

from endohelper.core.services.profile_service import (
    PROFILE_REPLACEMENTS_FILE,
    PROFILE_SETTINGS_FILE,
    PROFILES_DIR_NAME,
    ProfilePaths,
)
from endohelper.core.services.profile_service_specs import get_profile, normalize_profile_id


def resolve_profile_paths(app_dir: str, profile_id: str) -> ProfilePaths:
    profile = normalize_profile_id(profile_id)
    profile_dir = os.path.join(app_dir, PROFILES_DIR_NAME, profile)
    return ProfilePaths(
        settings_path=os.path.join(profile_dir, PROFILE_SETTINGS_FILE),
        replacements_path=os.path.join(profile_dir, PROFILE_REPLACEMENTS_FILE),
    )


def resolve_legacy_profile_paths(app_dir: str, profile_id: str) -> ProfilePaths:
    spec = get_profile(profile_id)
    return ProfilePaths(
        settings_path=os.path.join(app_dir, spec.settings_file),
        replacements_path=os.path.join(app_dir, spec.replacements_file),
    )


def ensure_profile_storage_paths(app_dir: str, profile_id: str) -> ProfilePaths:
    target = resolve_profile_paths(app_dir, profile_id)
    legacy = resolve_legacy_profile_paths(app_dir, profile_id)
    profile_dir = os.path.dirname(target.settings_path)
    try:
        os.makedirs(profile_dir, exist_ok=True)
    except Exception:
        pass

    if not os.path.exists(target.settings_path) and os.path.exists(legacy.settings_path):
        try:
            with open(legacy.settings_path, encoding="utf-8-sig") as source:
                settings = json.load(source)
            if isinstance(settings, dict):
                settings.pop("last_study_no", None)
                # Локальный импорт разрывает цикл profile_service -> paths -> config -> profile_store -> profile_service.
                from endohelper.config.atomic_io import atomic_write_json

                atomic_write_json(target.settings_path, settings, ensure_ascii=False, indent=2)
        except (OSError, ValueError):
            pass

    if not os.path.exists(target.replacements_path) and os.path.exists(legacy.replacements_path):
        try:
            shutil.copy2(legacy.replacements_path, target.replacements_path)
        except Exception:
            pass

    return target

import os
import shutil
import sys
from typing import Optional, Tuple

from endohelper.ui.app_utils_paths import get_app_dir, normalize_path


def ensure_protocol_texts_near_exe(
    folder_name: str = "protocol_texts_gastroscopy",
    legacy_folder_names: Optional[Tuple[str, ...]] = None,
) -> str:
    # Ensure protocol texts directory exists next to executable.
    # For PyInstaller onedir, copy from internal bundle when needed.
    app_dir = get_app_dir()
    target = os.path.join(app_dir, folder_name)
    legacy_names = tuple(legacy_folder_names or ())
    if not legacy_names and folder_name == "protocol_texts_gastroscopy":
        legacy_names = ("protocol_texts",)

    if os.path.isdir(target):
        return target

    # Try local legacy folder first and migrate to target.
    for legacy_name in legacy_names:
        legacy_name = str(legacy_name or "").strip()
        if not legacy_name or legacy_name == folder_name:
            continue
        legacy_target = os.path.join(app_dir, legacy_name)
        if not os.path.isdir(legacy_target):
            continue
        try:
            shutil.copytree(legacy_target, target)
        except Exception:
            pass
        if os.path.isdir(target):
            return target
        return legacy_target

    # frozen -> try copy from internal
    if getattr(sys, "frozen", False):
        internal_base = getattr(sys, "_MEIPASS", None)
        if internal_base:
            source = os.path.join(internal_base, folder_name)
            if not os.path.isdir(source):
                for legacy_name in legacy_names:
                    legacy_name = str(legacy_name or "").strip()
                    if not legacy_name or legacy_name == folder_name:
                        continue
                    candidate = os.path.join(internal_base, legacy_name)
                    if os.path.isdir(candidate):
                        source = candidate
                        break
            if os.path.isdir(source):
                try:
                    shutil.copytree(source, target)
                except Exception:
                    pass

    if os.path.isdir(target):
        return target
    for legacy_name in legacy_names:
        legacy_name = str(legacy_name or "").strip()
        if not legacy_name or legacy_name == folder_name:
            continue
        legacy_target = os.path.join(app_dir, legacy_name)
        if os.path.isdir(legacy_target):
            return legacy_target
    return target

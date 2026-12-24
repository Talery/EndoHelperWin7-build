"""Очистка данных прежних версий. Новые черновики не создаются."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from typing import Optional

from endohelper.config.atomic_io import atomic_write_json
from endohelper.core.services.profile_service import iter_profiles, resolve_profile_paths


_DRAFT_FILE = re.compile(r"(?:[0-9a-f]{64}\.ehdraft|tmp[a-z0-9_]{8}\.tmp)")


def _regular_path(root: Path, path: Path) -> bool:
    # Не переходить по ссылкам и точкам соединения каталогов Windows.
    current = root
    for part in path.relative_to(root).parts:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            return False
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise OSError("Перенаправленный путь")
    return True


def clear_legacy_patient_data(app_dir: str, local_data: Optional[str]) -> bool:
    """Очистить только известные записи текущей установки. При ошибке повторить при следующем запуске."""
    ok = os.name != "nt" or bool(local_data and os.path.isabs(local_data))
    if local_data and os.path.isabs(local_data):
        folder = hashlib.sha256(os.path.normcase(app_dir).encode()).hexdigest()[:16]
        directory = Path(local_data) / "EndoHelper" / "compact-drafts" / folder
        try:
            if _regular_path(Path(local_data), directory):
                for path in directory.iterdir():
                    if _DRAFT_FILE.fullmatch(path.name):
                        try:
                            path.unlink(missing_ok=True)
                        except OSError:
                            ok = False
        except OSError:
            ok = False

    root = Path(app_dir)
    for spec in iter_profiles():
        profile = resolve_profile_paths(app_dir, spec.profile_id)
        for path in (Path(profile.settings_path), root / spec.settings_file):
            try:
                if not _regular_path(root, path):
                    continue
                settings = json.loads(path.read_text(encoding="utf-8-sig"))
                if isinstance(settings, dict) and "last_study_no" in settings:
                    del settings["last_study_no"]
                    atomic_write_json(str(path), settings)
            except (OSError, ValueError):
                ok = False
    return ok

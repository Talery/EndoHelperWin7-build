from typing import Callable

from endohelper.core.errors import ValidationError


def resolve_dialog_initial_dir(
    current_dir: str,
    fallback_dir: str,
    is_dir: Callable[[str], bool],
) -> str:
    current = (current_dir or "").strip()
    if current and is_dir(current):
        return current
    return fallback_dir


def normalize_picked_path(
    picked_path: str,
    normalize_path: Callable[[str], str],
) -> str:
    path = (picked_path or "").strip()
    if not path:
        return ""
    return normalize_path(path)


def ensure_existing_dir(
    path: str,
    is_dir: Callable[[str], bool],
    error_message: str,
) -> str:
    value = (path or "").strip()
    if value and is_dir(value):
        return value
    raise ValidationError(error_message)

import os


def resolve_replacements_path(path: str, *, default_path: str) -> str:
    normalized = str(path or "").strip()
    if normalized:
        return os.path.abspath(normalized)
    return os.path.abspath(default_path)


def replacements_file_name(path: str, *, fallback_name: str) -> str:
    return os.path.basename(str(path or "").strip()) or str(fallback_name or "").strip()

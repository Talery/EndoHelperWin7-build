from __future__ import annotations

import os


def _word_file_format_from_ext(path: str) -> int:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docm":
        return 13
    if ext == ".dotx":
        return 14
    if ext == ".dotm":
        return 15
    return 16  # docx


def _maybe_short_path(path: str) -> str:
    try:
        import win32api

        return win32api.GetShortPathName(path)
    except (ImportError, OSError, AttributeError):
        return path


def _shorten_out_path(path: str) -> str:
    out_dir = os.path.dirname(path) or "."
    base = os.path.basename(path)
    if os.path.isdir(out_dir):
        out_dir = _maybe_short_path(out_dir)
    return os.path.join(out_dir, base)


def _normalize_preview_extension(template_path: str) -> str:
    ext = os.path.splitext(template_path)[1].lower()
    # Preview should be a regular document (not a template).
    if ext in (".dotx", ".dotm"):
        return ".docx"
    if ext in (".docx", ".docm", ".doc"):
        return ext
    return ".docx"


def _save_document(doc, out_path: str, fmt: int) -> None:
    # Повторный SaveAs после ошибки записи снова вызывает диалог занятого файла.
    save = getattr(doc, "SaveAs2", None)
    if save is None:
        save = doc.SaveAs
    save(out_path, FileFormat=fmt, AddToRecentFiles=False)

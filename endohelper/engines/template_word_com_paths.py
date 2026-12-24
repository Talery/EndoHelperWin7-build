from __future__ import annotations

import os
import tempfile
from contextlib import contextmanager
from typing import Callable, Iterator, MutableSet

import endohelper.engines.word_com_path_helpers as _path
import endohelper.engines.word_com_preview_helpers as _preview


def cleanup_preview_dir(path: str) -> None:
    _preview._cleanup_preview_dir(path)


def register_preview_dir(path: str, preview_dirs: MutableSet[str]) -> None:
    _preview._register_preview_dir(path, preview_dirs)


def cleanup_registered_preview_dirs(preview_dirs: MutableSet[str]) -> None:
    _preview._cleanup_registered_preview_dirs(preview_dirs)


def cleanup_stale_preview_dirs(
    preview_dir_prefix: str,
    preview_dirs: MutableSet[str],
    *,
    max_age_seconds: int = 7 * 24 * 60 * 60,
    min_interval_seconds: float = 300.0,
    logger=None,
) -> None:
    _preview._schedule_stale_preview_dirs_cleanup(
        preview_dir_prefix,
        preview_dirs,
        max_age_seconds=max_age_seconds,
        min_interval_seconds=min_interval_seconds,
        logger=logger,
    )


def word_file_format_from_ext(path: str) -> int:
    return _path._word_file_format_from_ext(path)


def maybe_short_path(path: str) -> str:
    return _path._maybe_short_path(path)


def shorten_out_path(path: str) -> str:
    return _path._shorten_out_path(path)


def normalize_preview_extension(template_path: str) -> str:
    return _path._normalize_preview_extension(template_path)


def save_document(doc, out_path: str, fmt: int) -> None:
    _path._save_document(doc, out_path, fmt)


def prepare_preview_output_path(
    preview_ext: str,
    *,
    mkdtemp: Callable[..., str],
    register_preview_dir: Callable[[str], None],
    maybe_short_path: Callable[[str], str],
) -> str:
    tmp_dir = mkdtemp(prefix="endohelper_preview_")
    register_preview_dir(tmp_dir)
    word_tmp_dir = maybe_short_path(tmp_dir)
    # Word не открывает одновременно два файла с одним именем из разных папок.
    suffix = os.path.basename(tmp_dir)[len("endohelper_preview_"):]
    return os.path.join(word_tmp_dir, f"preview.{suffix}{preview_ext}")


def copy_preview_source(source: str, target: str) -> None:
    if os.name == "nt":
        # На Windows переносим также дополнительные потоки исходного файла.
        from win32file import CopyFile

        from pywintypes import error as Win32Error

        try:
            CopyFile(source, target, True)
        except Win32Error as exc:
            if exc.winerror in (5, 32, 33):
                raise PermissionError("Шаблон недоступен для чтения или копирования.") from exc
            raise
        if not os.access(target, os.W_OK):
            import stat

            os.chmod(target, stat.S_IWRITE)
    else:
        import shutil

        shutil.copyfile(source, target)


@contextmanager
def working_template_copy(source: str) -> Iterator[str]:
    """Дать Word только отдельную копию незаполненного шаблона до закрытия документа."""
    ext = os.path.splitext(source)[1].lower()
    if ext not in (".doc", ".docx", ".docm", ".dotx", ".dotm"):
        raise ValueError("Неподдерживаемый тип шаблона Word.")
    folder = tempfile.mkdtemp(prefix="endohelper_preview_")
    try:
        # Полное расширение нужно для Documents.Add, даже на томах с именами 8.3.
        suffix = os.path.basename(folder)[len("endohelper_preview_"):]
        path = os.path.join(maybe_short_path(folder), f"print.{suffix}{ext}")
        try:
            copy_preview_source(source, path)
        except PermissionError as exc:
            raise PermissionError(
                "Не удалось создать копию шаблона Word. Проверьте доступ на чтение "
                "и запись во временную папку. Если шаблон заблокирован, закройте его в Word "
                "и повторите действие."
            ) from exc
        yield path
    finally:
        _preview._cleanup_preview_dir(folder)


def check_output_path(source: str, destination: str) -> None:
    """Проверить занятый результат без создания, очистки или переименования файла."""
    if not os.path.exists(destination):
        return
    try:
        if os.path.samefile(source, destination):
            raise ValueError("Нельзя записать результат поверх шаблона. Выберите другое имя.")
        fd = os.open(destination, os.O_WRONLY)
        os.close(fd)
    except PermissionError as exc:
        raise PermissionError(
            "Файл результата открыт или недоступен для записи. "
            "Закройте его или выберите другое имя."
        ) from exc


def prepare_fill_paths(
    template_path: str,
    out_path: str,
    *,
    path_exists: Callable[[str], bool],
    makedirs: Callable[..., None],
    maybe_short_path: Callable[[str], str],
    shorten_out_path: Callable[[str], str],
) -> tuple[str, str]:
    template_path_abs = os.path.abspath(template_path)
    out_path_abs = os.path.abspath(out_path)

    if not path_exists(template_path_abs):
        raise FileNotFoundError(f"Шаблон не найден: {template_path_abs}")

    out_dir = os.path.dirname(out_path_abs)
    if out_dir:
        makedirs(out_dir, exist_ok=True)

    return maybe_short_path(template_path_abs), shorten_out_path(out_path_abs)

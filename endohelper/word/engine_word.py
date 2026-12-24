from __future__ import annotations

from typing import Dict

from endohelper.engines.registry import get_template_engine


def _choose_engine_by_path(path: str):
    # Выбрать движок заполнения по расширению файла.
    return get_template_engine(path)


def _raise_word_unavailable_if_needed(exc: Exception) -> None:
    msg = str(exc)
    if "Word.Application" in msg or "Dispatch" in msg or "class not registered" in msg.lower():
        raise RuntimeError("Не удалось запустить Microsoft Word (не установлен или повреждён).") from exc


def fill_template_word(template_path: str, out_path: str, fields: Dict[str, str]) -> None:
    # Заполнить шаблон и сохранить в out_path.
    """
    Заполнить шаблон по плейсхолдерам {{Field}} и сохранить.
    Поддержка: docx/docm/dotx/dotm (MS Word), odt (LibreOffice).
    """
    engine = _choose_engine_by_path(template_path)
    try:
        engine.fill(template_path, out_path, fields)
    except Exception as e:
        # Дадим понятное сообщение, если MS Word не установлен / COM недоступен.
        _raise_word_unavailable_if_needed(e)
        raise


def preview_template_word(template_path: str, fields: Dict[str, str]) -> None:
    # Создать временный документ и открыть его.
    """
    Предпросмотр: создаёт временный файл и открывает его через систему.
    Для docx/docm откроется Word, для odt — LibreOffice (если установлен).
    """
    engine = _choose_engine_by_path(template_path)
    try:
        engine.preview(template_path, fields)
    except Exception as e:
        _raise_word_unavailable_if_needed(e)
        raise


def print_dialog_for_file(file_path: str) -> None:
    # Открыть диалог печати для файла.
    """
    Печать:
      - для Word-форматов: открывается диалог печати Word
      - для odt: просто открываем файл (печать вручную из LibreOffice)
    """
    engine = _choose_engine_by_path(file_path)
    engine.print_dialog(file_path)


def _print_dialog_for_template(template_path: str, fields: Dict[str, str]) -> bool:
    engine = _choose_engine_by_path(template_path)
    try:
        return engine.print_template_dialog(template_path, fields)
    except Exception as exc:
        _raise_word_unavailable_if_needed(exc)
        raise

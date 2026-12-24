from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Dict


class TemplateEngine(ABC):
    """
    Интерфейс движка шаблонов.
    Мы используем плейсхолдеры вида {{FieldName}}.
    """

    @abstractmethod
    def fill(self, template_path: str, out_path: str, fields: Dict[str, str]) -> None:
        # Заполнить шаблон и сохранить результат.
        """Заполнить шаблон и сохранить в out_path."""
        raise NotImplementedError

    @abstractmethod
    def preview(self, template_path: str, fields: Dict[str, str]) -> None:
        # Открыть предпросмотр с подстановками.
        """Открыть предпросмотр (без сохранения пользователем через диалог)."""
        raise NotImplementedError

    @abstractmethod
    def print_dialog(self, file_path: str) -> None:
        # Открыть диалог печати для готового файла.
        """Открыть окно печати для готового файла."""
        raise NotImplementedError

    def print_template_dialog(self, template_path: str, fields: Dict[str, str]) -> bool:
        """Fill a template for printing and return whether the print dialog was requested."""
        raise NotImplementedError

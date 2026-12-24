from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional


class StudySelectionError(ValueError):
    """The selected source cannot identify one study unambiguously."""


def missing_sheet(name: str) -> StudySelectionError:
    return StudySelectionError(f"Лист «{name}» отсутствует. Выберите лист таблицы заново.")


def duplicate_study(number: str) -> StudySelectionError:
    return StudySelectionError(
        f"Найдено несколько исследований с № {number}. "
        "Выберите лист с одной подходящей записью или уточните номер в таблице."
    )


class SheetEngine(ABC):
    @abstractmethod
    def list_sheet_names(self, path: str) -> List[str]:
        # Вернуть список листов в таблице.
        raise NotImplementedError

    @abstractmethod
    def list_headers(self, path: str, sheet_name: Optional[str], use_active_sheet: bool) -> List[str]:
        # Вернуть заголовки колонок из первой строки.
        raise NotImplementedError

    @abstractmethod
    def read_sheet(self, path: str, sheet_name: Optional[str], use_active_sheet: bool) -> List[Dict[str, Any]]:
        # Прочитать лист и вернуть список строк (dict).
        raise NotImplementedError

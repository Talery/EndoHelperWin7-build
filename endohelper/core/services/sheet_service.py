import os
from dataclasses import dataclass
from typing import List

from endohelper.core.errors import ValidationError
from endohelper.engines.registry import pick_sheet_engine as pick_sheet_engine_from_registry


@dataclass(frozen=True)
class SheetSelectorData:
    names: List[str]
    is_excel: bool


@dataclass(frozen=True)
class SheetSelectionResult:
    sheet_name: str
    use_active_sheet: bool
    log_message: str


@dataclass(frozen=True)
class SheetSelectorUiState:
    show_active_checkbox: bool
    combobox_state: str
    use_active_sheet: bool


def pick_sheet_engine(table_path: str):
    return pick_sheet_engine_from_registry(table_path)


def load_sheet_selector_data(table_path: str) -> SheetSelectorData:
    engine, is_excel = pick_sheet_engine(table_path)
    names = engine.list_sheet_names(table_path)
    if not names:
        raise ValidationError("В таблице не найдено листов")
    return SheetSelectorData(names=names, is_excel=is_excel)


def pick_initial_sheet_name(names: List[str], current_sheet_name: str) -> str:
    items = list(names or [])
    if not items:
        return ""
    current = (current_sheet_name or "").strip()
    if current and current in items:
        return current
    return items[0]


def build_sheet_selector_ui_state(is_excel: bool, use_active_sheet: bool) -> SheetSelectorUiState:
    if not bool(is_excel):
        return SheetSelectorUiState(
            show_active_checkbox=False,
            combobox_state="readonly",
            use_active_sheet=False,
        )
    active = bool(use_active_sheet)
    return SheetSelectorUiState(
        show_active_checkbox=True,
        combobox_state="disabled" if active else "readonly",
        use_active_sheet=active,
    )


def resolve_sheet_selection_save(
    names: List[str],
    chosen_sheet_name: str,
    use_active_sheet: bool,
    is_excel: bool,
) -> SheetSelectionResult:
    items = list(names or [])
    if not items:
        raise ValidationError("В таблице не найдено листов")

    chosen = (chosen_sheet_name or "").strip()
    if not chosen or chosen not in items:
        chosen = items[0]

    use_active = bool(use_active_sheet) if bool(is_excel) else False
    return SheetSelectionResult(
        sheet_name=chosen,
        use_active_sheet=use_active,
        log_message=f"Лист таблицы выбран: {chosen}",
    )

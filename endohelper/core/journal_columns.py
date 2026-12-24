"""Сопоставление заголовков выбранного листа без чтения данных пациентов."""

import re
from collections import Counter
from typing import Dict, Iterable, List, Mapping, Optional, Tuple

from endohelper.engines.sheet_base import StudySelectionError
from endohelper.schema import COLUMN_DEFAULTS, COLUMN_LABELS


def _normalize(text: str) -> str:
    return re.sub(r"[\s_.,:/()–—-]+", "", text.casefold().replace("ё", "е"))


_ALIASES = {
    "date": (
        "Дата исследования", "Дата иссл.", "Дата исслед.", "Дата проведения исследования",
        "Дата процедуры",
    ),
    "study_no": (
        "№ исследования", "Номер исследования", "№ иссл.", "Номер иссл.",
        "№ исслед.", "№ иссл-я", "№ протокола", "Номер протокола",
    ),
    "fio": (
        "Пациент", "ФИО пациента", "ФИО больного", "Фамилия имя отчество",
        "Фамилия имя отчество пациента",
    ),
    "birth_date": ("Дата рожд.", "Дата рож.", "Д.Р.", "Дата рождения пациента"),
    "doctor": (
        "ФИО врача", "Врач (ФИО)", "Врач эндоскопист", "Эндоскопист", "ФИО врача эндоскописта",
    ),
    "nurse": (
        "МС", "М/с (ФИО)", "Медицинская сестра", "ФИО медсестры", "ФИО м/с",
        "ФИО медицинской сестры",
    ),
    "device_no": (
        "Аппарат", "Аппарат №", "Номер аппарата", "№ апп.", "Модель аппарата",
        "Эндоскоп", "Эндоскоп №", "№ эндоскопа", "Номер эндоскопа", "Модель эндоскопа",
        "Гастроскоп", "Колоноскоп", "Бронхоскоп",
    ),
}
_NAMES = {
    key: {_normalize(name) for name in (default, *_ALIASES.get(key, ()))}
    for key, default in COLUMN_DEFAULTS.items()
}


def match_columns(
    headers: Iterable[str],
    mapping: Optional[Mapping[str, str]] = None,
    cells: Optional[Mapping[str, str]] = None,
) -> Tuple[Dict[str, str], List[str]]:
    """Вернуть найденные заголовки и ключи с несколькими кандидатами."""
    columns = [(name, _normalize(name)) for name in headers if name]
    mapping = mapping or {}
    cells = cells or {}
    matched = {}
    ambiguous = []
    for key, default in COLUMN_DEFAULTS.items():
        if str(cells.get(key) or "").strip():
            continue
        selected = str(mapping.get(key) or default).strip()
        names = _NAMES[key]
        candidates = [name for name, _ in columns if name == selected]
        # Точный ручной выбор имеет приоритет. Штатные названия в профилях
        # различаются, поэтому разрешаем их синонимы при смене журнала.
        if selected == default or (not candidates and _normalize(selected) in names):
            candidates = [name for name, normalized in columns if normalized in names]

        if len(candidates) == 1:
            matched[key] = candidates[0]
        elif len(candidates) > 1:
            ambiguous.append(key)
    # Ручная настройка одного поля может занять заголовок другого.
    counts = Counter(matched.values())
    for key, name in list(matched.items()):
        if counts[name] > 1:
            ambiguous.append(key)
            del matched[key]
    return matched, ambiguous


def resolve_journal_columns(
    headers: Iterable[str],
    mapping: Optional[Mapping[str, str]],
    cells: Optional[Mapping[str, str]],
    ignore_empty: bool,
) -> Dict[str, str]:
    """Проверить соответствие до поиска номера и сохранить ручные настройки."""
    cells = cells or {}
    matched, ambiguous = match_columns(headers, mapping, cells)
    if ambiguous:
        labels = ", ".join(COLUMN_LABELS[key] for key in ambiguous)
        raise StudySelectionError(
            f"Неоднозначные колонки: {labels}. Укажите ячейку «Старт» в «Соответствии колонок»."
        )
    optional = {"address"}
    if ignore_empty:
        optional.update(("device_no", "department"))
    missing = [
        label for key, label in COLUMN_LABELS.items()
        if key not in optional and key not in matched and not str(cells.get(key) or "").strip()
    ]
    if missing:
        raise StudySelectionError(
            "Не найдены колонки: " + ", ".join(missing) + ". Проверьте «Соответствие колонок»."
        )
    return {**(mapping or {}), **matched}

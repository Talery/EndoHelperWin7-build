"""Готовые формы находок колоноскопии."""
from copy import deepcopy
from typing import Any, Dict, List, Tuple

COLON_SITES = (
    "В сигмовидной кишке",
    "В нисходящей ободочной кишке",
    "В области селезёночного изгиба",
    "В поперечной ободочной кишке",
    "В области печёночного изгиба",
    "В восходящей ободочной кишке",
    "В слепой кишке",
    "В ободочной кишке",
)


def _form(amounts: Tuple[str, ...], *, rectum: bool = False) -> dict:
    fields: List[Dict[str, Any]] = []
    prefix = "В прямой кишке" if rectum else "[site]"
    if not rectum:
        fields.append({"key": "site", "label": "Локализация", "type": "choice",
                       "options": list(COLON_SITES), "required": True})
    fields.extend([
        {"key": "amount", "label": "Количество", "type": "choice",
         "options": list(amounts), "required": True},
        {"key": "cm", "label": "Размер до, см", "type": "number"},
        {"key": "note", "label": "Уточнение", "type": "text"},
    ])
    return {
        "fields": fields,
        "description": prefix + " — [amount][?cm] размером до [cm] см[/cm][?note], [note][/note].",
        "conclusion": prefix + " — [amount].",
    }


_EROSIONS = ("одна эрозия", "единичные эрозии", "множественные эрозии")
_ULCERS = ("одна язва", "единичные язвы", "множественные язвы")
_FORMS = {
    "stomach": {
        "Дивертикулы": _form(("один дивертикул", "единичные дивертикулы", "множественные дивертикулы")),
        "Эрозии": _form(_EROSIONS),
        "Язвы": _form(_ULCERS),
    },
    "esophagus": {
        "Эрозии": _form(_EROSIONS, rectum=True),
        "Язвы": _form(_ULCERS, rectum=True),
    },
}


def colon_forms() -> dict:
    """Возвращает копии форм ободочной и прямой кишки для конструктора."""
    return deepcopy(_FORMS)


def normalize_colon_fields(form: dict, values: dict) -> None:
    """Нормализует копию введённых полей только для штатных форм."""
    if not any(form in items.values() for items in _FORMS.values()):
        return
    if values["cm"]:
        from endohelper.core.smart_protocol import numeric_cm

        size = numeric_cm(values["cm"])
        if not size:
            raise ValueError("Укажите положительный размер в см или оставьте поле пустым.")
        values["cm"] = size
    values["note"] = values["note"].rstrip(".").rstrip()

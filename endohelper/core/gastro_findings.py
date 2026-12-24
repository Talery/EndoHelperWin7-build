"""Подстановки для описаний и заключений профиля гастроскопии."""

import re
from typing import Dict

ANTRUM = "В антральном отделе желудка"
BODY = "В теле желудка"
ALL = "Во всех отделах желудка"
DUODENUM = "двенадцатиперстной кишки"

_SITE = {
    ANTRUM: "антрального отдела желудка",
    BODY: "тела желудка",
    "В нижней трети тела желудка": "нижней трети тела желудка",
    "В средней трети тела желудка": "средней трети тела желудка",
    "В верхней трети тела желудка": "верхней трети тела желудка",
    "В дне желудка": "дна желудка",
    "В кардиальном отделе желудка": "кардиального отдела желудка",
    "В области угла желудка": "области угла желудка",
    "В препилорическом отделе желудка": "препилорического отдела желудка",
    "В культе желудка": "культи желудка",
    "В области анастомоза": "области анастомоза",
    "В желудке": "желудка",
    "В луковице " + DUODENUM: "луковицы " + DUODENUM,
    "В области верхнего изгиба " + DUODENUM: "верхнего изгиба " + DUODENUM,
    "В постбульбарном отделе " + DUODENUM: "постбульбарного отдела " + DUODENUM,
    "В нисходящей части " + DUODENUM: "нисходящей части " + DUODENUM,
    "В нижней горизонтальной части " + DUODENUM: "нижней горизонтальной части " + DUODENUM,
    "В двенадцатиперстной кишке": DUODENUM,
}

# Степень привязана к анатомической границе, а не к позиции в списке.
KIMURA = {
    "Только антральный отдел": ("C-1", ""),
    "Малая кривизна, дистальная часть тела": ("C-2", "малую кривизну дистальной части тела"),
    "Малая кривизна, проксимальная часть тела": ("C-3", "малую кривизну проксимальной части тела"),
    "Переход малой кривизны на переднюю стенку": ("O-1", "область перехода малой кривизны на переднюю стенку тела"),
    "Передняя стенка тела": ("O-2", "переднюю стенку тела"),
    "До большой кривизны": ("O-3", "стенки тела вплоть до большой кривизны"),
}

_ULCERS = {
    "одна язва": "Язвенный дефект",
    "один язвенный дефект": "Язвенный дефект",
    "единичные язвы": "Единичные язвенные дефекты",
    "единичные язвенные дефекты": "Единичные язвенные дефекты",
    "множественные язвы": "Множественные язвенные дефекты",
    "множественные язвенные дефекты": "Множественные язвенные дефекты",
}
_DEFECTS = {
    "одна язва": "определяется язвенный дефект",
    "один язвенный дефект": "определяется язвенный дефект",
    "одна эрозия": "определяется эрозия",
    "один эрозивный дефект": "определяется эрозивный дефект",
    "единичные язвы": "определяются единичные язвенные дефекты",
    "единичные язвенные дефекты": "определяются единичные язвенные дефекты",
    "множественные язвы": "определяются множественные язвенные дефекты",
    "множественные язвенные дефекты": "определяются множественные язвенные дефекты",
    "единичные эрозии": "определяются единичные эрозии",
    "единичные эрозивные дефекты": "определяются единичные эрозивные дефекты",
    "множественные эрозии": "определяются множественные эрозии",
    "множественные эрозивные дефекты": "определяются множественные эрозивные дефекты",
}

EROSION_BEDS = {
    "с чистым дном": "Эрозивная",
    "с фибрином на дне": "Эрозивная",
    "с гематином на дне": "Геморрагическая",
    "с фибрином и гематином на дне": "Геморрагическая",
}

_SITE_WORDS = {
    "желудке": "желудка", "желудок": "желудка",
    "отделе": "отдела", "отдел": "отдела",
    "теле": "тела", "тело": "тела",
    "дне": "дна", "дно": "дна",
    "угле": "угла", "угол": "угла",
    "культе": "культи", "культя": "культи",
    "кишке": "кишки", "кишка": "кишки",
    "луковице": "луковицы",
    "изгибе": "изгиба",
    "стенке": "стенки",
    "кривизне": "кривизны",
    "пищеводе": "пищевода",
    "анастомозе": "анастомоза",
}


def _plural_option(option: str) -> bool:
    low = option.strip().casefold()
    if not low:
        return False
    first = low.split()[0]
    if first in ("единичные", "множественные", "несколько", "многочисленные",
                 "две", "два", "три", "четыре", "пять"):
        return True
    if first.isdigit() and int(first) > 1:
        return True
    return bool(re.search(r"(?:ые|ие|ых|их)$", first))


def _site_genitive_fallback(option: str) -> str:
    text = option.strip()
    if text.casefold().startswith("в "):
        text = text[2:].strip()
    words = []
    for word in text.split():
        low = word.casefold()
        if low in _SITE_WORDS:
            words.append(_SITE_WORDS[low])
        elif low.endswith("ом") and len(low) > 3:
            words.append(word[:-2] + "ого")
        elif low.endswith("ем") and len(low) > 3:
            words.append(word[:-2] + "его")
        else:
            words.append(word)
    return " ".join(words)


def _defect_fallback(option: str) -> str:
    text = option.strip()
    if not text:
        return ""
    return ("определяются " if _plural_option(text) else "определяется ") + text


def _ulcer_fallback(option: str) -> str:
    text = option.strip()
    if not text:
        return ""
    low = text.casefold()
    for prefix in ("одна ", "один ", "одно "):
        if low.startswith(prefix):
            rest = text[len(prefix):].strip()
            return rest[:1].upper() + rest[1:]
    return text[:1].upper() + text[1:]


def _spread_fallback(option: str) -> str:
    text = option.strip()
    return text[:1].lower() + text[1:] if text else ""


_SUBSTITUTIONS = {
    "site_genitive": ("site", _SITE, _site_genitive_fallback),
    "defect": ("amount", _DEFECTS, _defect_fallback),
    "ulcer": ("amount", _ULCERS, _ulcer_fallback),
    "spread": ("extent", {key: value[1] for key, value in KIMURA.items()}, _spread_fallback),
}


def add_gastro_fields(form: dict, fields: dict, values: Dict[str, str]) -> None:
    """Регистрирует только запрошенные шаблоном формы слов, сохраняя поля автора."""
    templates = form.get("description", "") + form.get("conclusion", "")
    for key, (source, mapping, fallback) in _SUBSTITUTIONS.items():
        if key in fields or (f"[{key}]" not in templates and f"[?{key}]" not in templates):
            continue
        field = fields.get(source, {})
        options = field.get("options", [])
        if (field.get("type") != "choice" or not field.get("required") or not options):
            raise ValueError(
                f"Для [{key}] нужно обязательное поле выбора {source} с вариантами.")
        fields[key] = {"type": "text"}
        raw = values.get(source, "")
        values[key] = mapping.get(raw, fallback(raw)) if raw else ""

"""Локальная проверка оформления, без изменения клинического текста."""
import re
from typing import NamedTuple

from endohelper.core.protocol_modules import build_conclusion_from_modules


class Issue(NamedTuple):
    section: str
    code: str
    message: str
    fragment: str = ""


_FIELDS = re.compile(r"\[[\w-]+\]|\{\{?[\w.-]+\}\}?|_{3,}|единичными/множественными", re.I)
_SIZE = re.compile(r"(?<!\w)(?:размер\w*\s+(?:до\s+)?|до\s+)(?:см|мм)\b", re.I)
_NORMAL = re.compile(r"\bслизистая(?:\s+оболочка)?(?:\s+\w+){0,3}\s+(?:без изменений|не изменена)\b", re.I)
_POSITIVE = re.compile(r"\b(?:эрози[яиюй]|эрозивн\w+\s+дефект\w*|язвенн\w+\s+дефект\w*|язв[аыу]|полип(?:ы|а)?|грыжа)\b", re.I)
_NEG = re.compile(r"(?:\bбез\b|\bнет\b|\bне\s+(?:был\w*\s+)?(?:выяв|обнаруж|определ|визуализ|найд)|\bотсутств)", re.I)
_EROSION = re.compile(r"\bэрози(?:[яиюй]|вн\w*)\b", re.I)
_SENTENCE = re.compile(r"[^.!?\n]+(?:[.]\d+[^.!?\n]*)*")


def norm(value):
    return " ".join(value.casefold().replace("ё", "е").split()).strip(" .!?")


def numeric_cm(raw):
    value = raw.strip().replace(".", ",")
    if re.fullmatch(r"\d{1,5}(?:,\d{1,5})?", value) and re.search("[1-9]", value):
        return value
    return None


def erosion_text(values):
    amount = values["count"].lower()
    text = values["site"] + " " + amount + (" эрозия" if amount == "одна" else " эрозии")
    if values.get("shape"):
        text += " " + values["shape"]
    text += " размером до " + values["cm"] + " см"
    if values.get("bed"):
        text += ", " + values["bed"]
    return text + "."


def structured(section, name, definition):
    # Только штатные формулировки. Пользовательские шаблоны обрабатываем как есть.
    expected = {
        ("stomach", "Эрозии"): ("append_field", "ANTRUM_MUCOSA", "с единичными/множественными эрозивными дефектами по стенкам, размерами до [cm] см, с фибрином на дне"),
        ("duodenum", "Эрозии ДПК"): ("set_field", "MUCOSA_D", "гиперемирована, отечна, с единичными/множественными эрозивными дефектами размерами до [cm] см"),
    }.get((section, name))
    if not expected or not definition or len(definition.patches) != 1:
        return False
    patch = definition.patches[0]
    return (patch.get("op"), patch.get("field"), patch.get("value")) == expected


def check_text(sections, conclusion, gastro=True):
    issues = []
    for key, text in list(sections.items()) + [("conclusion", conclusion)]:
        if not text.strip() and key != "conclusion":
            issues.append(Issue(key, "empty", "Раздел пуст."))
        for regex, code, title in [(_FIELDS, "field", "Проверьте незаполненное поле"),
                                   (_SIZE, "size", "Пропущен размер")]:
            for fragment in dict.fromkeys(regex.findall(text)):
                issues.append(Issue(key, code, f"{title} «{fragment}».", fragment))
        seen = set()
        positive = []
        for item in _SENTENCE.finditer(text):
            raw = item.group().strip()
            value = norm(raw)
            if len(value) >= 8 and value in seen:
                issues.append(Issue(key, "duplicate", f"Повтор фразы «{raw[:65]}».", raw))
            seen.add(value)
            if gastro and key != "conclusion" and not _NEG.search(raw):
                positive.extend(_POSITIVE.findall(raw))
        if positive and _NORMAL.search(text):
            issues.append(Issue(key, "conflict", "Сверьте описание слизистой и находку в этом разделе.",
                                _NORMAL.search(text).group()))
        if any(_EROSION.search(s) for s in positive) and not _EROSION.search(conclusion):
            issues.append(Issue(key, "mismatch", "В описании есть упоминание эрозий. Сверьте заключение.",
                                next(s for s in positive if _EROSION.search(s))))
    return issues


def compare_modules(sections, conclusion, selected, definitions, params, erosion_warnings=()):
    issues = []
    for key, names in selected.items():
        for name in names:
            definition = definitions.get(key, {}).get(name)
            if not definition:
                continue
            labels = build_conclusion_from_modules({key: [name]}, definitions, params)
            redundant = key in erosion_warnings and structured(key, name, definition)
            if not redundant and labels and norm(labels[0]) and norm(labels[0]) not in norm(conclusion):
                issues.append(Issue(key, "label", f"Для «{name}» не найдена формулировка из шаблона заключения."))
            if not sections.get(key):
                continue
            values = params.get(key, {}).get(name, {})
            for param in set(re.findall(r"[\[{](cm\d*)[\]}]", str(definition.patches), re.I)):
                if not str(values.get(param.lower(), "")).strip():
                    issues.append(Issue(key, "parameter", f"«{name}» — не заполнено поле {param}."))
    return issues

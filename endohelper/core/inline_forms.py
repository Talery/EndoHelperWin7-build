"""Формы действий из выделенного текста Compact."""
import re
from typing import List, Optional, Tuple

from endohelper.core.exam_parameters import validate_parameter
from endohelper.core.finding_forms import validate_form

_NUMBER = re.compile(r"(?<![\w.,\-–—/])(\d+(?:[.,]\d+)?)")
_CM = re.compile(r"\s*см\b", re.IGNORECASE)
_CM_WORD = re.compile(r"см(?![A-Za-zА-Яа-яЁё0-9_])", re.IGNORECASE)


def number_span(text: str) -> Optional[Tuple[int, int]]:
    """Индексы единственного отдельного числа с запятой или точкой."""
    if not isinstance(text, str):
        raise ValueError("Текст должен быть строкой.")
    spans: List[Tuple[int, int]] = []
    for match in _NUMBER.finditer(text):
        end = match.end()
        tail = text[end:]
        if tail[:1] and (tail[0].isalnum() or tail[0] == "_") and not _CM_WORD.match(tail):
            continue
        if tail[:1] in ("-", "–", "—", "/") or re.match(r"[.,]\d", tail):
            continue
        before = text[:match.start()].rstrip()
        after = tail.lstrip()
        if before.endswith(("-", "–", "—")) and before[:-1].rstrip()[-1:].isdigit():
            continue
        if after[:1] in ("-", "–", "—") and after[1:].lstrip()[:1].isdigit():
            continue
        spans.append(match.span())
    return spans[0] if len(spans) == 1 else None


def validate_target(text: str, selected: str, *, numeric: bool) -> None:
    """Исключает неоднозначную замену и изменение части числа."""
    start = text.find(selected)
    if not selected or start < 0 or start != text.rfind(selected):
        raise ValueError("Выделите уникальную фразу основного текста отдела.")
    if numeric:
        span = number_span(selected)
        if span:
            bounds = (start + span[0], start + span[1])
            if any(match.span() == bounds for match in _NUMBER.finditer(text)):
                return
        raise ValueError("Выделите число целиком, вместе с дробной частью.")


def _literal(text: str) -> str:
    if not isinstance(text, str):
        raise ValueError("Текст должен быть строкой.")
    if "[" in text or "]" in text:
        raise ValueError("В тексте недопустимы квадратные скобки шаблона.")
    return text


def _number_field(cm: bool) -> dict:
    if cm:
        return {"key": "cm", "label": "Размер, см", "type": "number", "required": True}
    return {"key": "number", "label": "Число", "type": "number", "required": True}


def _number_template(source: str) -> Tuple[str, bool]:
    text = _literal(source)
    span = number_span(text)
    if span is None:
        raise ValueError("Нужно ровно одно отдельное число в тексте.")
    start, end = span
    cm = bool(_CM.match(text, end))
    token = "cm" if cm else "number"
    return text[:start] + "[" + token + "]" + text[end:], cm


def build_form(kind: str, selected: str, *, description: str = "", conclusion: str = "",
               options: str = "", variable: bool = False) -> dict:
    """Создаёт и проверяет форму находки или параметра для действия."""
    if kind in ("finding", "toggle", "template") and not _literal(description).strip():
        raise ValueError("Укажите описание.")
    if kind in ("finding", "toggle"):
        _literal(conclusion)
    if kind == "finding":
        if variable:
            body, cm = _number_template(description)
            form = {"fields": [_number_field(cm)], "description": body,
                    "conclusion": conclusion}
        else:
            form = {"fields": [{"key": "note", "label": "Заметка", "type": "text"}],
                    "description": description + "[?note] [note][/note]",
                    "conclusion": conclusion}
        validate_form(form)
        return form
    if kind in ("toggle", "template"):
        form = {"fields": [{"key": "flag", "label": "Применить", "type": "check"}],
                "description": description,
                "conclusion": conclusion if kind == "toggle" else "",
                "action": "append"}
        validate_parameter(form)
        return form
    if kind == "replace":
        if not isinstance(options, str):
            raise ValueError("Варианты замены должны быть многострочной строкой.")
        values = [line.strip() for line in options.splitlines() if line.strip()]
        if not values:
            raise ValueError("Добавьте хотя бы один вариант замены.")
        form = {"fields": [{"key": "choice", "label": "Замена", "type": "choice",
                            "options": values, "required": True}],
                "description": "[choice]", "conclusion": "", "action": "phrase",
                "target": selected}
        validate_parameter(form)
        return form
    if kind == "number":
        body, cm = _number_template(selected)
        form = {"fields": [{"key": "flag", "label": "Применить", "type": "check"},
                           _number_field(cm)],
                "description": body, "conclusion": "", "action": "phrase",
                "target": selected}
        validate_parameter(form)
        return form
    raise ValueError("Неизвестный вид действия: %s" % kind)

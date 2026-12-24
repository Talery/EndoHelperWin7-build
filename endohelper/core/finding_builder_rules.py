"""Правила редактирования полей конструктора находок и параметров."""
import re
from typing import Dict, List, Optional, Tuple

from endohelper.core.exam_parameters import render_parameter
from endohelper.core.finding_forms import render_row

_TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "h", "ц": "c", "ч": "ch", "ш": "sh", "щ": "sch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}


def suggest_key(label: str, form: dict, exclude: Optional[dict] = None) -> str:
    """Подбирает свободный ключ, исключая само редактируемое поле."""
    raw = "".join(_TRANSLIT.get(ch, ch) for ch in label.lower())
    key = re.sub("[^a-z0-9]+", "_", raw).strip("_") or "field"
    if not key[0].isalpha():
        key = "p_" + key
    taken = {str(f.get("key", "")).casefold()
             for f in form.get("fields", []) if f is not exclude}
    candidate = key
    number = 2
    while candidate in taken:
        candidate = f"{key}_{number}"
        number += 1
    return candidate


def parse_options(raw: str) -> List[str]:
    """Убирает пустой хвост, оставляя пропуски и повторы для проверки формы."""
    parts = [part.strip() for part in raw.replace("\n", ";").split(";")]
    while parts and not parts[-1]:
        parts.pop()
    return parts


def preview_form(form: dict, *, parameters: bool = False) -> Tuple[str, str]:
    """Подставляет учебные значения в черновик с помощью штатного рендерера."""
    values: Dict[str, str] = {}
    for field in form.get("fields", []):
        key = str(field.get("key", "")).strip()
        if not key:
            continue
        kind = str(field.get("type", "text"))
        label = str(field.get("label", "")).casefold()
        if kind == "choice":
            options = [str(o) for o in field.get("options", []) or []]
            nonempty = [o for o in options if o.strip()]
            values[key] = (nonempty or options or ["значение"])[0]
        elif kind == "number":
            is_size = any(t in key.casefold() or t in label
                          for t in ("size", "cm", "размер", "см"))
            values[key] = "0,5" if is_size else "1"
        elif kind == "check":
            values[key] = "1"
        else:
            values[key] = "текст"
    if parameters:
        return render_parameter(form, values, preview=True)
    return render_row(form, values, preview=True)

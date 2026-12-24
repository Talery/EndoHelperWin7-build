import re
from typing import Dict, List, Mapping, Set

from endohelper.ui.editors.constants import (
    SECTIONS,
    section_for_template_file,
    template_files_for_sections,
)

# Ищем [VARNAME] где VARNAME: буквы/цифры/подчёркивание, не начинаем с цифры
# Для совместимости также поддерживаем {VARNAME}
_VAR_RE = re.compile(r"\[([A-Za-z_][A-Za-z0-9_]*)\]|\{([A-Za-z_][A-Za-z0-9_]*)\}")


def extract_vars_from_text(text: str) -> Set[str]:
    # Найти переменные вида [VARNAME] / {VARNAME} в тексте.
    if not text:
        return set()
    matches = _VAR_RE.findall(text)
    out = set()
    for a, b in matches:
        out.add(a or b)
    return out


def scan_vars_from_templates(
    texts_by_filename: Dict[str, str],
    section_template_files: Mapping[str, str] = None,
) -> Dict[str, List[str]]:
    # Просканировать все шаблоны и вернуть переменные по секциям.
    """
    texts_by_filename: {"esophagus.txt": "...", ...}
    Возвращает:
      {"esophagus": ["ANTRUM_MUCOSA", "BODY_MUCOSA", ...], ...}
    """
    result = {sec: set() for sec in SECTIONS}

    for fn in template_files_for_sections(SECTIONS, section_template_files):
        sec = section_for_template_file(fn, section_template_files)
        if not sec:
            sec = fn.split(".")[0].strip()
        content = texts_by_filename.get(fn, "") or ""
        result.setdefault(sec, set()).update(extract_vars_from_text(content))

    # отсортируем красиво
    return {sec: sorted(list(vars_set), key=lambda s: s.lower()) for sec, vars_set in result.items()}

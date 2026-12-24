from __future__ import annotations

import re
from typing import Dict, Iterable, Set, Tuple


_PH_RE = re.compile(r"\{\{([A-Za-z0-9_]+)\}\}|\[\[([A-Za-z0-9_]+)\]\]")


def normalize_fields(fields: Dict[str, str]) -> Dict[str, str]:
    # Привести значения полей к строкам для стабильной подстановки.
    """
    Гарантируем строковые значения, чтобы подстановка была стабильной.
    """
    out: Dict[str, str] = {}
    for k, v in (fields or {}).items():
        out[str(k)] = "" if v is None else str(v)
    return out


def placeholder_tokens(key: str) -> Tuple[str, str]:
    # Сгенерировать оба поддерживаемых placeholder-синтаксиса для ключа.
    key = str(key)
    return f"{{{{{key}}}}}", f"[[{key}]]"


def extract_placeholder_keys(text: str) -> Set[str]:
    # Извлечь имена переменных из {{Key}} и [[Key]].
    if not text:
        return set()
    if "{{" not in text and "[[" not in text:
        return set()
    out: Set[str] = set()
    for a, b in _PH_RE.findall(text):
        out.add(a or b)
    return out


def _iter_placeholder_pairs(fields: Dict[str, str]) -> Iterable[Tuple[str, str]]:
    # Построить пары (placeholder, value) для всех полей.
    for key, value in (fields or {}).items():
        for token in placeholder_tokens(key):
            yield token, value


def apply_placeholders(text: str, fields: Dict[str, str]) -> str:
    # Заменить {{Key}}/[[Key]] на значение в тексте.
    """
    Простая замена плейсхолдеров:
      {{Key}} -> value
      [[Key]] -> value
    """
    if not text:
        return text
    fields = normalize_fields(fields)

    result = text
    for token, value in _iter_placeholder_pairs(fields):
        result = result.replace(token, value)
    return result

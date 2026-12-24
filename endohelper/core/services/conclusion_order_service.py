import re
from typing import Dict, List, Tuple


_SENTENCE_RE = re.compile(r"(?:[^.!?]|(?<=\d)\.(?=\d))+(?:[.!?]+|$)", re.UNICODE)
_SPACE_RE = re.compile(r"\s+")


def normalize_conclusion_item(value: str) -> str:
    text = str(value or "").strip()
    text = re.sub(r"[.!?]+$", "", text).strip()
    text = _SPACE_RE.sub(" ", text)
    return text.casefold()


def split_conclusion_items(value: str) -> List[str]:
    text = str(value or "")
    if not text.strip():
        return []
    items: List[str] = []
    for match in _SENTENCE_RE.finditer(text):
        raw = (match.group(0) or "").strip()
        if not raw:
            continue
        item = re.sub(r"[.!?]+$", "", raw).strip()
        if item:
            items.append(item)
    return items


def split_conclusion_items_with_spans(value: str) -> List[Tuple[int, int, str]]:
    text = str(value or "")
    if not text.strip():
        return []
    spans: List[Tuple[int, int, str]] = []
    for match in _SENTENCE_RE.finditer(text):
        raw = (match.group(0) or "").strip()
        if not raw:
            continue
        item = re.sub(r"[.!?]+$", "", raw).strip()
        if not item:
            continue
        spans.append((int(match.start()), int(match.end()), item))
    return spans


def reorder_conclusion_text(
    text: str, spans: List[Tuple[int, int, str]], source: int, target: int
) -> str:
    """Перенести фразу со знаками препинания, оставив пробелы и отступы на местах."""
    phrases = [text[start:end].strip() for start, end, _ in spans]
    phrases.insert(target, phrases.pop(source))
    parts = []
    pos = 0
    for i, (start, end, _) in enumerate(spans):
        raw = text[start:end]
        parts.append(text[pos:start + len(raw) - len(raw.lstrip())])
        phrase = phrases[i]
        if i < len(spans) - 1 and not phrase.endswith((".", "!", "?")):
            phrase += "."
        parts.append(phrase)
        pos = start + len(raw.rstrip())
    parts.append(text[pos:])
    return "".join(parts)


def join_conclusion_items(items: List[str]) -> str:
    clean = [str(item or "").strip() for item in (items or []) if str(item or "").strip()]
    if not clean:
        return ""
    text = ". ".join(clean).strip()
    return text if text.endswith(".") else text + "."


def sanitize_priority_map(value) -> Dict[str, int]:
    if not isinstance(value, dict):
        return {}
    out: Dict[str, int] = {}
    for raw_key, raw_rank in value.items():
        key = normalize_conclusion_item(str(raw_key or ""))
        if not key:
            continue
        try:
            rank = int(raw_rank)
        except Exception:
            continue
        if rank < 0:
            continue
        out[key] = rank
    return out


def apply_conclusion_priority(items: List[str], priority_map: Dict[str, int]) -> List[str]:
    source = [str(item or "").strip() for item in (items or []) if str(item or "").strip()]
    if not source:
        return []
    priorities = sanitize_priority_map(priority_map)
    if not priorities:
        return source

    def _sort_key(pair):
        index, item = pair
        key = normalize_conclusion_item(item)
        if key in priorities:
            return (0, priorities[key], index)
        return (1, index, index)

    ordered = sorted(list(enumerate(source)), key=_sort_key)
    return [item for _idx, item in ordered]


def build_priority_map_from_order(items: List[str]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    rank = 0
    for item in items or []:
        key = normalize_conclusion_item(str(item or ""))
        if not key:
            continue
        if key in out:
            continue
        out[key] = rank
        rank += 1
    return out

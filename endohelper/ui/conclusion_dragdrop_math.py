from typing import List, Optional, Tuple


def drag_label(text: str, max_len: int = 56) -> str:
    value = str(text or "").strip()
    if len(value) <= max_len:
        return value
    return value[: max_len - 1].rstrip() + "…"


def item_index_for_offset(spans: List[Tuple[int, int, str]], offset: int) -> Optional[int]:
    if not spans:
        return None
    clamped = max(0, int(offset))
    for idx, (start, end, _item) in enumerate(spans):
        if start <= clamped < end:
            return idx
        if clamped < start:
            return idx
    return len(spans) - 1


def insert_index_for_offset(spans: List[Tuple[int, int, str]], offset: int) -> int:
    if not spans:
        return 0
    clamped = max(0, int(offset))
    first_start = spans[0][0]
    if clamped <= first_start:
        return 0
    for idx, (start, end, _item) in enumerate(spans):
        midpoint = start + max(1, (end - start) // 2)
        if clamped <= midpoint:
            return idx
        if clamped <= end:
            return idx + 1
    return len(spans)

from __future__ import annotations

import re
from typing import List


def parse_batch_study_numbers(raw: str, max_items: int = 200) -> List[str]:
    text = str(raw or "").strip()
    if not text:
        return []

    try:
        limit = max(1, int(max_items))
    except Exception:
        limit = 200

    tokens = [part for part in re.split(r"[\s,;]+", text) if part]
    if not tokens:
        return []

    out: List[str] = []
    seen = set()

    def _append(value: str) -> None:
        if len(out) >= limit:
            return
        key = str(value or "").strip()
        if not key or key in seen:
            return
        seen.add(key)
        out.append(key)

    for token in tokens:
        if len(out) >= limit:
            break
        part = str(token or "").strip()
        if not part:
            continue

        range_match = re.fullmatch(r"(\d+)\s*-\s*(\d+)", part)
        if not range_match:
            _append(part)
            continue

        start_raw, end_raw = range_match.groups()
        start_no = int(start_raw)
        end_no = int(end_raw)
        width = 0
        if start_raw.startswith("0") or end_raw.startswith("0"):
            width = max(len(start_raw), len(end_raw))

        step = 1 if end_no >= start_no else -1
        current = start_no
        while True:
            rendered = str(current).zfill(width) if width else str(current)
            _append(rendered)
            if len(out) >= limit or current == end_no:
                break
            current += step

    return out

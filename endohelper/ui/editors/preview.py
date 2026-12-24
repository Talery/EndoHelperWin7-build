import re
from dataclasses import dataclass
from typing import Dict, Mapping, Tuple


_PLACEHOLDER_RE = re.compile(r"\[([A-Za-z_][A-Za-z0-9_]*)\]|\{([A-Za-z_][A-Za-z0-9_]*)\}")


@dataclass(frozen=True)
class RenderedPreview:
    text: str
    missing_keys: Tuple[str, ...]
    missing_spans: Tuple[Tuple[int, int], ...]


def _normalized_values(values: Mapping[str, object]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    if not isinstance(values, Mapping):
        return out
    for raw_key, raw_value in values.items():
        key = str(raw_key or "").strip().lower()
        if not key:
            continue
        value = str(raw_value or "").strip()
        if value:
            out[key] = value
    return out


def _collect_missing_spans(text: str, missing_key_map: Dict[str, str]) -> Tuple[Tuple[int, int], ...]:
    spans = []
    if not text or not missing_key_map:
        return ()
    for match in _PLACEHOLDER_RE.finditer(text):
        key = (match.group(1) or match.group(2) or "").strip().lower()
        if key and key in missing_key_map:
            spans.append((match.start(), match.end()))
    return tuple(spans)


def render_preview_text(source_text: str, values: Mapping[str, object]) -> RenderedPreview:
    source = str(source_text or "")
    normalized = _normalized_values(values)
    missing_map: Dict[str, str] = {}

    def _replace(match: re.Match) -> str:
        key_raw = (match.group(1) or match.group(2) or "").strip()
        key = key_raw.lower()
        if key and key in normalized:
            return normalized[key]
        if key and key not in missing_map:
            missing_map[key] = key_raw
        return match.group(0)

    rendered = _PLACEHOLDER_RE.sub(_replace, source)
    missing_keys = tuple(
        missing_map[k]
        for k in sorted(missing_map.keys(), key=lambda item: item.lower())
    )
    spans = _collect_missing_spans(rendered, missing_map)
    return RenderedPreview(text=rendered, missing_keys=missing_keys, missing_spans=spans)

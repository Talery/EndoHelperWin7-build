from typing import Optional


_MARKER_R = "\u0420"
_MARKER_S = "\u0421"


def looks_mojibake(text: Optional[str]) -> bool:
    value = str(text or "")
    if not value:
        return False

    letters = [ch for ch in value if ch.isalpha()]
    if not letters:
        return False

    marker_count = sum(1 for ch in value if ch in (_MARKER_R, _MARKER_S))
    marker_ratio = float(marker_count) / float(len(letters))
    has_latin1 = any(0x00A0 <= ord(ch) <= 0x00FF for ch in value)

    if marker_count >= 3 and (has_latin1 or marker_ratio >= 0.45):
        return True
    return False


def safe_ui_text(primary: Optional[str], fallback: str) -> str:
    value = str(primary or "")
    if looks_mojibake(value):
        return str(fallback or "")
    return value


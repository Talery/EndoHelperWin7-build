from __future__ import annotations

from typing import Callable, Dict, Iterable, Mapping, Sequence, Tuple


def get_section_titles_for_menu(getter: Callable[[], object]) -> Dict[str, str]:
    if not callable(getter):
        return {}
    try:
        data = getter() or {}
    except Exception:
        return {}
    if not isinstance(data, dict):
        return {}
    return dict(data)


def get_visible_sections_for_menu(
    getter: Callable[[], object],
    allowed_sections: Sequence[str],
) -> Tuple[str, ...]:
    allowed = tuple(str(item or "").strip() for item in (allowed_sections or ()) if str(item or "").strip())
    if not callable(getter):
        return allowed
    try:
        raw = getter() or ()
    except Exception:
        return allowed
    out = []
    for section in raw:
        name = str(section or "").strip()
        if name in allowed and name not in out:
            out.append(name)
    return tuple(out) if out else allowed


def section_label_for_menu(section: str, section_titles: Mapping[str, str], default_titles: Mapping[str, str]) -> str:
    label = str((section_titles or {}).get(section, "")).strip()
    if label:
        return label
    return str((default_titles or {}).get(section, section))

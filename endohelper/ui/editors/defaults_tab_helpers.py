from typing import List, Sequence, Tuple

from endohelper.ui.editors.constants import SECTIONS
from endohelper.ui.editors.text_guard import safe_ui_text


SECTION_FALLBACK_LABELS = {
    "esophagus": "\u041f\u0438\u0449\u0435\u0432\u043e\u0434",
    "stomach": "\u0416\u0435\u043b\u0443\u0434\u043e\u043a",
    "duodenum": "\u0414\u041f\u041a",
}


def resolve_section_options(owner) -> List[Tuple[str, str]]:
    getter = getattr(owner, "get_defaults_section_options", None)
    if callable(getter):
        try:
            options = []
            for item in getter() or []:
                if not isinstance(item, (tuple, list)) or len(item) < 2:
                    continue
                section = str(item[1] or "").strip()
                if not section:
                    continue
                fallback_label = SECTION_FALLBACK_LABELS.get(section, section)
                label = safe_ui_text(str(item[0] or "").strip(), fallback_label)
                if label:
                    options.append((label, section))
            if options:
                return options
        except Exception:
            pass
    return [(SECTION_FALLBACK_LABELS.get(section, section), section) for section in SECTIONS]


def selected_section(selected: str, section_options: Sequence[Tuple[str, str]]) -> str:
    raw_selected = str(selected or "").strip()
    for label, section in section_options:
        if raw_selected == label or raw_selected == section:
            return section
    return raw_selected or "esophagus"


def vars_caption(vars_list: List[str], *, vars_prefix: str, vars_none: str) -> str:
    if vars_list:
        preview = ", ".join(vars_list[:8])
        if len(vars_list) > 8:
            preview += "\u2026"
        return vars_prefix + preview
    return vars_none

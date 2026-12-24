import re
from typing import Dict, Mapping, Optional


HOTKEY_ACTION_GENERATE = "generate"
HOTKEY_ACTION_PREVIEW = "preview"
HOTKEY_ACTION_PRINT = "print"
HOTKEY_ACTION_SHEET_SELECTOR = "sheet_selector"
HOTKEY_ACTION_COLUMN_MAPPING = "column_mapping"
HOTKEY_ACTION_OPEN_SETTINGS = "open_settings"
HOTKEY_ACTION_OPEN_EDITOR = "open_editor"
HOTKEY_ACTION_OPEN_HELP = "open_help"
HOTKEY_ACTION_FOCUS_STUDY = "focus_study"

HOTKEY_ACTION_SAVE_TAB = "save_tab"
HOTKEY_ACTION_SAVE_ALL = "save_all"
HOTKEY_ACTION_REFRESH_HINTS = "refresh_hints"
HOTKEY_ACTION_OPEN_SNAPSHOTS = "open_snapshots"

HOTKEY_APP_ACTIONS = (
    HOTKEY_ACTION_GENERATE,
    HOTKEY_ACTION_PREVIEW,
    HOTKEY_ACTION_PRINT,
    HOTKEY_ACTION_SHEET_SELECTOR,
    HOTKEY_ACTION_COLUMN_MAPPING,
    HOTKEY_ACTION_OPEN_SETTINGS,
    HOTKEY_ACTION_OPEN_EDITOR,
    HOTKEY_ACTION_OPEN_HELP,
    HOTKEY_ACTION_FOCUS_STUDY,
)

HOTKEY_EDITOR_ACTIONS = (
    HOTKEY_ACTION_SAVE_TAB,
    HOTKEY_ACTION_SAVE_ALL,
    HOTKEY_ACTION_REFRESH_HINTS,
    HOTKEY_ACTION_OPEN_SNAPSHOTS,
)

HOTKEY_ACTIONS = HOTKEY_APP_ACTIONS + HOTKEY_EDITOR_ACTIONS

HOTKEY_ACTION_LABELS = {
    HOTKEY_ACTION_GENERATE: "Сформировать",
    HOTKEY_ACTION_PREVIEW: "Предпросмотр",
    HOTKEY_ACTION_PRINT: "Печать",
    HOTKEY_ACTION_SHEET_SELECTOR: "Выбор листа",
    HOTKEY_ACTION_COLUMN_MAPPING: "Соответствие колонок",
    HOTKEY_ACTION_OPEN_SETTINGS: "Центр настроек",
    HOTKEY_ACTION_OPEN_EDITOR: "Редактор протоколов",
    HOTKEY_ACTION_OPEN_HELP: "Помощь",
    HOTKEY_ACTION_FOCUS_STUDY: "Фокус: № исследования",
    HOTKEY_ACTION_SAVE_TAB: "Сохранить вкладку",
    HOTKEY_ACTION_SAVE_ALL: "Сохранить всё",
    HOTKEY_ACTION_REFRESH_HINTS: "Обновить подсказки",
    HOTKEY_ACTION_OPEN_SNAPSHOTS: "История снимков",
}

DEFAULT_HOTKEYS_MAP = {
    HOTKEY_ACTION_GENERATE: "<F9>",
    HOTKEY_ACTION_PREVIEW: "<F8>",
    HOTKEY_ACTION_PRINT: "<F10>",
    HOTKEY_ACTION_SHEET_SELECTOR: "<Control-l>",
    HOTKEY_ACTION_COLUMN_MAPPING: "<Control-Shift-l>",
    HOTKEY_ACTION_OPEN_SETTINGS: "<F6>",
    HOTKEY_ACTION_OPEN_EDITOR: "<Control-e>",
    HOTKEY_ACTION_OPEN_HELP: "<F1>",
    HOTKEY_ACTION_FOCUS_STUDY: "<Alt-n>",
    HOTKEY_ACTION_SAVE_TAB: "<Control-s>",
    HOTKEY_ACTION_SAVE_ALL: "<Control-Shift-s>",
    HOTKEY_ACTION_REFRESH_HINTS: "<F5>",
    HOTKEY_ACTION_OPEN_SNAPSHOTS: "<Control-h>",
}

_MODIFIER_ALIASES = {
    "ctrl": "Control",
    "control": "Control",
    "alt": "Alt",
    "shift": "Shift",
}
_MODIFIER_ORDER = ("Control", "Alt", "Shift")
_F_KEY_RE = re.compile(r"^f([1-9]|1[0-2])$", re.IGNORECASE)


def _normalize_token(token: object) -> str:
    return str(token or "").strip()


def parse_hotkey_sequence(value: object) -> Optional[str]:
    raw = _normalize_token(value)
    if not raw:
        return None

    body = raw
    if raw.startswith("<") and raw.endswith(">"):
        body = raw[1:-1].strip()
    if not body:
        return None

    parts = [chunk for chunk in re.split(r"[+\-]", body) if chunk]
    if not parts:
        return None

    raw_mods = parts[:-1]
    raw_key = parts[-1]
    key_norm = _normalize_token(raw_key)
    if not key_norm:
        return None

    modifiers = []
    for token in raw_mods:
        normalized = _MODIFIER_ALIASES.get(_normalize_token(token).lower())
        if not normalized:
            return None
        if normalized not in modifiers:
            modifiers.append(normalized)

    key = ""
    if _F_KEY_RE.match(key_norm):
        key = key_norm.upper()
    elif len(key_norm) == 1 and key_norm.isalnum():
        key = key_norm.lower()
    elif key_norm.lower() == "space":
        key = "space"
    else:
        return None

    ordered_mods = [name for name in _MODIFIER_ORDER if name in modifiers]
    sequence_tokens = ordered_mods + [key]
    return "<" + "-".join(sequence_tokens) + ">"


def format_hotkey_for_ui(value: object) -> str:
    sequence = parse_hotkey_sequence(value)
    if not sequence:
        return ""
    body = sequence[1:-1]
    parts = [chunk for chunk in body.split("-") if chunk]
    if not parts:
        return ""

    mods = []
    key = parts[-1]
    for token in parts[:-1]:
        if token == "Control":
            mods.append("Ctrl")
        elif token == "Alt":
            mods.append("Alt")
        elif token == "Shift":
            mods.append("Shift")

    if key.lower() == "space":
        key_label = "Space"
    elif _F_KEY_RE.match(key):
        key_label = key.upper()
    else:
        key_label = key.upper()

    return "+".join(mods + [key_label]) if mods else key_label


def normalize_hotkeys_map(value: object) -> Dict[str, str]:
    raw = value if isinstance(value, Mapping) else {}
    normalized: Dict[str, str] = {}
    used_sequences = set()

    for action in HOTKEY_ACTIONS:
        candidate = parse_hotkey_sequence(raw.get(action))
        if not candidate:
            candidate = DEFAULT_HOTKEYS_MAP[action]
        if candidate in used_sequences:
            fallback = DEFAULT_HOTKEYS_MAP[action]
            if fallback not in used_sequences:
                candidate = fallback
            else:
                continue
        normalized[action] = candidate
        used_sequences.add(candidate)

    for action in HOTKEY_ACTIONS:
        if action not in normalized:
            fallback = DEFAULT_HOTKEYS_MAP[action]
            if fallback in used_sequences:
                continue
            normalized[action] = fallback
            used_sequences.add(fallback)

    return normalized

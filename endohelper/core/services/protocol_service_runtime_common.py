from __future__ import annotations

import re
from typing import Callable, Dict, List, Optional, Tuple

from endohelper.core.protocol_modules import ModuleDef


BASE_DEFAULTS_KEY = "__base_default__"

# Supported dynamic placeholders in module labels/conclusion/patches.
# `cm` - numeric/text size marker, `txt` - free text marker.
_CM_PARAM_RE = re.compile(r"\[((?:cm|txt)\d*)\]|\{((?:cm|txt)\d*)\}", re.IGNORECASE)


def as_dict(value):
    return value if isinstance(value, dict) else {}


def normalize_choice_key(value: str) -> str:
    text = str(value or "").replace("\u00a0", " ").strip()
    if not text:
        return ""
    return " ".join(text.split()).casefold()


def match_variant_key(variants: Dict[str, str], raw_value: str) -> str:
    target = normalize_choice_key(raw_value)
    if not target:
        return ""
    for variant_key in variants.keys():
        if normalize_choice_key(variant_key) == target:
            return variant_key
    return ""


def extract_cm_param_keys_from_text(text: str) -> List[str]:
    keys: List[str] = []
    for match in _CM_PARAM_RE.finditer(str(text or "")):
        key = (match.group(1) or match.group(2) or "").strip().lower()
        if key and key not in keys:
            keys.append(key)
    return keys


def module_param_keys(module_def: Optional[ModuleDef]) -> Tuple[str, ...]:
    if not module_def:
        return ()
    out: List[str] = []

    def extend(text: str) -> None:
        for key in extract_cm_param_keys_from_text(text):
            if key not in out:
                out.append(key)

    extend(module_def.name)
    extend(module_def.conclusion)
    for patch in module_def.patches or []:
        extend(str((patch or {}).get("value") or ""))
    return tuple(out)


def pick_default_choice(
    variants: Dict[str, str],
    *,
    normal_word: str,
    choose_default_fn: Callable[[Dict[str, str]], str],
) -> str:
    variants_map = as_dict(variants)
    if not variants_map:
        return ""
    if normal_word in variants_map:
        return normal_word
    matched_normal = match_variant_key(variants_map, normal_word)
    if matched_normal:
        return matched_normal
    return choose_default_fn(variants_map) or next(iter(variants_map.keys()), "")


def extract_base_defaults(defaults_by_section: Dict[str, Dict[str, str]]) -> Dict[str, str]:
    payload = defaults_by_section if isinstance(defaults_by_section, dict) else {}
    raw = payload.get(BASE_DEFAULTS_KEY, {})
    if not isinstance(raw, dict):
        return {}
    out: Dict[str, str] = {}
    for raw_section, raw_choice in raw.items():
        section = str(raw_section or "").strip().lower()
        if section not in ("esophagus", "stomach", "duodenum"):
            continue
        choice = str(raw_choice or "").strip()
        if choice:
            out[section] = choice
    return out


def pick_default_choice_for_section(
    section: str,
    variants: Dict[str, str],
    defaults_by_section: Dict[str, Dict[str, str]],
    *,
    normal_word: str,
    choose_default_fn: Callable[[Dict[str, str]], str],
) -> str:
    variants_map = as_dict(variants)
    if not variants_map:
        return ""
    section_key = str(section or "").strip().lower()
    preferred = extract_base_defaults(defaults_by_section).get(section_key, "")
    matched_preferred = match_variant_key(variants_map, preferred)
    if matched_preferred:
        return matched_preferred
    return pick_default_choice(
        variants_map,
        normal_word=normal_word,
        choose_default_fn=choose_default_fn,
    )


def ensure_protocol_assets(value, protocol_assets_type):
    variants_es = {}
    variants_st = {}
    variants_du = {}
    mods_es = {}
    mods_st = {}
    mods_du = {}
    defaults = {}

    if isinstance(value, protocol_assets_type):
        return value

    if isinstance(value, (tuple, list)) and len(value) == 3:
        variants_raw, modules_raw, defaults_raw = value

        if isinstance(variants_raw, (tuple, list)) and len(variants_raw) == 3:
            variants_es = as_dict(variants_raw[0])
            variants_st = as_dict(variants_raw[1])
            variants_du = as_dict(variants_raw[2])

        if isinstance(modules_raw, (tuple, list)) and len(modules_raw) == 3:
            mods_es = as_dict(modules_raw[0])
            mods_st = as_dict(modules_raw[1])
            mods_du = as_dict(modules_raw[2])

        defaults = as_dict(defaults_raw)

    return protocol_assets_type(
        esophagus_variants=variants_es,
        stomach_variants=variants_st,
        duodenum_variants=variants_du,
        esophagus_modules=mods_es,
        stomach_modules=mods_st,
        duodenum_modules=mods_du,
        defaults_by_section=defaults,
    )

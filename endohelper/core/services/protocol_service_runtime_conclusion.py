from __future__ import annotations

from typing import Dict, Mapping, Tuple

from endohelper.core.protocol_modules import ModuleDef
from endohelper.core.services import protocol_service_runtime_common as _common

SectionModules = Tuple[
    Dict[str, ModuleDef],
    Dict[str, ModuleDef],
    Dict[str, ModuleDef],
]


def normalize_conclusion_aliases(value) -> Dict[str, Dict[str, str]]:
    if not isinstance(value, dict):
        return {}
    out: Dict[str, Dict[str, str]] = {}
    for section in ("esophagus", "stomach", "duodenum"):
        section_value = value.get(section, {})
        if not isinstance(section_value, dict):
            continue
        normalized: Dict[str, str] = {}
        for raw_key, raw_alias in section_value.items():
            key = str(raw_key or "").strip()
            if not key:
                continue
            alias = str(raw_alias or "").strip()
            if not alias:
                continue
            normalized[key] = alias
        if normalized:
            out[section] = normalized
    return out


def resolve_conclusion_choice(
    value: str,
    aliases: Mapping[str, str],
    *,
    normal_word: str,
    require_opt_in: bool = False,
) -> str:
    choice = str(value or "").strip()
    if not choice:
        return normal_word
    if choice.lower() == normal_word.lower():
        return normal_word
    alias = str((aliases or {}).get(choice, "") or "").strip()
    if require_opt_in:
        return alias if alias else normal_word
    return alias or choice


def resolve_opt_in_conclusion_choice(
    value: str,
    aliases: Mapping[str, str],
    *,
    normal_word: str,
) -> str:
    choice = str(value or "").strip()
    if not choice:
        return ""
    if choice.lower() == normal_word.lower():
        return normal_word
    alias = str((aliases or {}).get(choice, "") or "").strip()
    return alias or ""


def build_protocol_conclusion_text(
    active_profile_id: str,
    visible_sections: Tuple[str, ...],
    section_choices: Mapping[str, str],
    selected_modules_by_section: Dict[str, list],
    modules_by_section: SectionModules,
    module_params_by_section: Dict[str, Dict[str, Dict[str, str]]],
    conclusion_aliases_by_section: Mapping[str, Dict[str, str]],
    conclusion_priority: Dict[str, int],
    *,
    normal_word: str,
    default_if_all_normal: str,
    gastroscopy_profile_id: str,
    colonoscopy_profile_id: str,
    bronchoscopy_profile_id: str,
    build_auto_conclusion_fn,
    sanitize_priority_map_fn,
    split_conclusion_items_fn,
    apply_conclusion_priority_fn,
    join_conclusion_items_fn,
) -> str:
    profile_id = str(active_profile_id or "").strip().lower()
    visible = set(visible_sections or ())
    selected_modules = _common.as_dict(selected_modules_by_section)
    has_checked_modules = any(bool(items) for items in selected_modules.values())

    normalized_choices = {
        "esophagus": str((section_choices or {}).get("esophagus", normal_word) or "")
        if "esophagus" in visible
        else normal_word,
        "stomach": str((section_choices or {}).get("stomach", normal_word) or "")
        if "stomach" in visible
        else normal_word,
        "duodenum": str((section_choices or {}).get("duodenum", normal_word) or "")
        if "duodenum" in visible
        else normal_word,
    }
    aliases = normalize_conclusion_aliases(conclusion_aliases_by_section)
    require_opt_in = profile_id in (
        gastroscopy_profile_id,
        colonoscopy_profile_id,
        bronchoscopy_profile_id,
    )

    if require_opt_in:
        opted_in = {
            section: resolve_opt_in_conclusion_choice(
                normalized_choices[section],
                aliases.get(section, {}),
                normal_word=normal_word,
            )
            for section in ("esophagus", "stomach", "duodenum")
        }
        explicit_normals = all(
            str(normalized_choices.get(section, "") or "").strip().lower() == normal_word.lower()
            for section in visible
        )
        if explicit_normals and not has_checked_modules:
            return default_if_all_normal
        if not has_checked_modules and not any(
            str(value or "").strip() and str(value or "").strip().lower() != normal_word.lower()
            for value in opted_in.values()
        ):
            return ""
        es_choice = str(opted_in["esophagus"] or normal_word).strip()
        st_choice = str(opted_in["stomach"] or normal_word).strip()
        du_choice = str(opted_in["duodenum"] or normal_word).strip()
    else:
        es_choice = resolve_conclusion_choice(
            normalized_choices["esophagus"],
            aliases.get("esophagus", {}),
            normal_word=normal_word,
        )
        st_choice = resolve_conclusion_choice(
            normalized_choices["stomach"],
            aliases.get("stomach", {}),
            normal_word=normal_word,
        )
        du_choice = resolve_conclusion_choice(
            normalized_choices["duodenum"],
            aliases.get("duodenum", {}),
            normal_word=normal_word,
        )

    conclusion = build_auto_conclusion_fn(
        esophagus_choice=es_choice,
        stomach_choice=st_choice,
        duodenum_choice=du_choice,
        selected_modules_by_section=selected_modules,
        modules_by_section=modules_by_section,
        module_params_by_section=module_params_by_section,
    )
    priorities = sanitize_priority_map_fn(conclusion_priority)
    items = split_conclusion_items_fn(conclusion)
    if items and priorities:
        ordered = apply_conclusion_priority_fn(items, priorities)
        if ordered != items:
            conclusion = join_conclusion_items_fn(ordered)
    return conclusion

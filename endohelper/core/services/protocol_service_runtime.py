from __future__ import annotations

from typing import Dict, List, Mapping, Optional, Tuple

from endohelper.core.protocol_modules import ModuleDef
from endohelper.core.services import protocol_service_runtime_common as _common
from endohelper.core.services import protocol_service_runtime_conclusion as _conclusion
from endohelper.core.services import protocol_service_runtime_modules as _modules

SectionModules = Tuple[
    Dict[str, ModuleDef],
    Dict[str, ModuleDef],
    Dict[str, ModuleDef],
]
BASE_DEFAULTS_KEY = _common.BASE_DEFAULTS_KEY


def as_dict(value):
    return _common.as_dict(value)


def normalize_choice_key(value: str) -> str:
    return _common.normalize_choice_key(value)


def match_variant_key(variants: Dict[str, str], raw_value: str) -> str:
    return _common.match_variant_key(variants, raw_value)


def extract_cm_param_keys_from_text(text: str) -> List[str]:
    return _common.extract_cm_param_keys_from_text(text)


def module_param_keys(module_def: Optional[ModuleDef]) -> Tuple[str, ...]:
    return _common.module_param_keys(module_def)


def pick_default_choice(
    variants: Dict[str, str],
    *,
    normal_word: str,
    choose_default_fn,
) -> str:
    return _common.pick_default_choice(
        variants,
        normal_word=normal_word,
        choose_default_fn=choose_default_fn,
    )


def extract_base_defaults(defaults_by_section: Dict[str, Dict[str, str]]) -> Dict[str, str]:
    return _common.extract_base_defaults(defaults_by_section)


def pick_default_choice_for_section(
    section: str,
    variants: Dict[str, str],
    defaults_by_section: Dict[str, Dict[str, str]],
    *,
    normal_word: str,
    choose_default_fn,
) -> str:
    return _common.pick_default_choice_for_section(
        section,
        variants,
        defaults_by_section,
        normal_word=normal_word,
        choose_default_fn=choose_default_fn,
    )


def ensure_protocol_assets(value, protocol_assets_type):
    return _common.ensure_protocol_assets(value, protocol_assets_type)


def module_params_cache_key(module_params_for_section: Dict[str, Dict[str, str]]) -> Tuple:
    return _modules.module_params_cache_key(module_params_for_section)


def build_section_cache_key(
    section: str,
    choice: str,
    selected_modules: List[str],
    base_text: str,
    defaults_for_section: Dict[str, str],
    module_params_for_section: Dict[str, Dict[str, str]],
) -> Tuple:
    return _modules.build_section_cache_key(
        section=section,
        choice=choice,
        selected_modules=selected_modules,
        base_text=base_text,
        defaults_for_section=defaults_for_section,
        module_params_for_section=module_params_for_section,
    )


def has_cm_placeholder(text: str) -> bool:
    return _modules.has_cm_placeholder(text)


def module_needs_cm(module_def: Optional[ModuleDef]) -> bool:
    return _modules.module_needs_cm(module_def)


def module_label(name: str) -> str:
    return _modules.module_label(name)


def update_module_params(
    params_by_section: Dict[str, Dict[str, Dict[str, str]]],
    section: str,
    module_name: str,
    param_key_or_value: str,
    param_value: Optional[str] = None,
) -> Dict[str, Dict[str, Dict[str, str]]]:
    return _modules.update_module_params(
        params_by_section=params_by_section,
        section=section,
        module_name=module_name,
        param_key_or_value=param_key_or_value,
        param_value=param_value,
    )


def build_module_rows(
    module_defs: Dict[str, ModuleDef],
    preselected_modules: List[str],
    module_params_for_section: Dict[str, Dict[str, str]],
    *,
    row_state_type,
    module_is_insert_fn,
) -> List[object]:
    return _modules.build_module_rows(
        module_defs=module_defs,
        preselected_modules=preselected_modules,
        module_params_for_section=module_params_for_section,
        row_state_type=row_state_type,
        module_is_insert_fn=module_is_insert_fn,
    )


def extract_selected_module_names(flags: Dict[str, bool]) -> List[str]:
    return _modules.extract_selected_module_names(flags)


def resolve_section_text(
    cache: Dict[Tuple, str],
    section: str,
    choice: str,
    variants: Dict[str, str],
    selected_modules: List[str],
    defaults_by_section: Dict[str, Dict[str, str]],
    module_params_by_section: Dict[str, Dict[str, Dict[str, str]]],
    modules_by_section: SectionModules,
    *,
    build_section_text_fn,
) -> Tuple[str, Dict[Tuple, str]]:
    return _modules.resolve_section_text(
        cache=cache,
        section=section,
        choice=choice,
        variants=variants,
        selected_modules=selected_modules,
        defaults_by_section=defaults_by_section,
        module_params_by_section=module_params_by_section,
        modules_by_section=modules_by_section,
        build_section_text_fn=build_section_text_fn,
    )


def normalize_conclusion_aliases(value) -> Dict[str, Dict[str, str]]:
    return _conclusion.normalize_conclusion_aliases(value)


def resolve_conclusion_choice(
    value: str,
    aliases: Mapping[str, str],
    *,
    normal_word: str,
    require_opt_in: bool = False,
) -> str:
    return _conclusion.resolve_conclusion_choice(
        value,
        aliases,
        normal_word=normal_word,
        require_opt_in=require_opt_in,
    )


def build_protocol_conclusion_text(
    active_profile_id: str,
    visible_sections: Tuple[str, ...],
    section_choices: Mapping[str, str],
    selected_modules_by_section: Dict[str, List[str]],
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
    return _conclusion.build_protocol_conclusion_text(
        active_profile_id=active_profile_id,
        visible_sections=visible_sections,
        section_choices=section_choices,
        selected_modules_by_section=selected_modules_by_section,
        modules_by_section=modules_by_section,
        module_params_by_section=module_params_by_section,
        conclusion_aliases_by_section=conclusion_aliases_by_section,
        conclusion_priority=conclusion_priority,
        normal_word=normal_word,
        default_if_all_normal=default_if_all_normal,
        gastroscopy_profile_id=gastroscopy_profile_id,
        colonoscopy_profile_id=colonoscopy_profile_id,
        bronchoscopy_profile_id=bronchoscopy_profile_id,
        build_auto_conclusion_fn=build_auto_conclusion_fn,
        sanitize_priority_map_fn=sanitize_priority_map_fn,
        split_conclusion_items_fn=split_conclusion_items_fn,
        apply_conclusion_priority_fn=apply_conclusion_priority_fn,
        join_conclusion_items_fn=join_conclusion_items_fn,
    )

from typing import Dict, Mapping, Tuple

from endohelper.core.protocol_modules import module_is_insert
from endohelper.core.protocol_texts import (
    DEFAULT_CONCLUSION_IF_ALL_NORMAL,
    NORMAL_WORD,
    apply_modules_for_section,
    build_conclusion_from_selections,
    choose_default,
    load_all_variants_and_modules,
    load_variants,
)
from endohelper.core.services import protocol_service_runtime as _runtime
from endohelper.core.services.conclusion_order_service import (
    apply_conclusion_priority,
    join_conclusion_items,
    sanitize_priority_map,
    split_conclusion_items,
)
from endohelper.core.services.profile_service import (
    PROFILE_BRONCHOSCOPY,
    PROFILE_COLONOSCOPY,
    PROFILE_GASTROSCOPY,
)
from endohelper.core.services.protocol_service_assets_api import (
    BASE_DEFAULTS_KEY,
    ProtocolAssets,
    ModuleRowState,
    SectionModules,
)
from endohelper.core.services import protocol_service_modules_api as _modules_api


def _as_dict(value):
    return _runtime.as_dict(value)


def _normalize_choice_key(value: str) -> str:
    return _runtime.normalize_choice_key(value)


def _match_variant_key(variants: Dict[str, str], raw_value: str) -> str:
    return _runtime.match_variant_key(variants, raw_value)


module_param_keys = _modules_api.module_param_keys
extract_base_defaults = _modules_api.extract_base_defaults
ensure_protocol_assets = _modules_api.ensure_protocol_assets
module_params_cache_key = _modules_api.module_params_cache_key
build_section_cache_key = _modules_api.build_section_cache_key
has_cm_placeholder = _modules_api.has_cm_placeholder
module_needs_cm = _modules_api.module_needs_cm
module_label = _modules_api.module_label
update_module_params = _modules_api.update_module_params
extract_selected_module_names = _modules_api.extract_selected_module_names


def pick_default_choice(variants: Dict[str, str]) -> str:
    return _runtime.pick_default_choice(
        variants,
        normal_word=NORMAL_WORD,
        choose_default_fn=choose_default,
    )


def pick_default_choice_for_section(
    section: str,
    variants: Dict[str, str],
    defaults_by_section: Dict[str, Dict[str, str]],
) -> str:
    return _runtime.pick_default_choice_for_section(
        section,
        variants,
        defaults_by_section,
        normal_word=NORMAL_WORD,
        choose_default_fn=choose_default,
    )


def pick_default_choices(assets: ProtocolAssets) -> Tuple[str, str, str]:
    return (
        pick_default_choice_for_section("esophagus", assets.esophagus_variants, assets.defaults_by_section),
        pick_default_choice_for_section("stomach", assets.stomach_variants, assets.defaults_by_section),
        pick_default_choice_for_section("duodenum", assets.duodenum_variants, assets.defaults_by_section),
    )


def load_protocol_assets(
    texts_dir: str,
    section_template_files: Mapping[str, str] = None,
    section_module_files: Mapping[str, str] = None,
) -> ProtocolAssets:
    raw = load_all_variants_and_modules(
        texts_dir,
        section_template_files=section_template_files,
        section_module_files=section_module_files,
    )
    return ensure_protocol_assets(raw)


def load_template_variants(template_file_path: str) -> Dict[str, str]:
    return _runtime.as_dict(load_variants(template_file_path))


def build_module_rows(
    module_defs: Dict[str, object],
    preselected_modules: list,
    module_params_for_section: Dict[str, Dict[str, str]],
):
    return _modules_api.build_module_rows(
        module_defs=module_defs,
        preselected_modules=preselected_modules,
        module_params_for_section=module_params_for_section,
        module_is_insert_fn=module_is_insert,
    )


def build_section_text(
    section: str,
    base_text: str,
    selected_modules: list,
    modules_by_section: SectionModules,
    defaults_by_section: Dict[str, Dict[str, str]],
    module_params_by_section: Dict[str, Dict[str, Dict[str, str]]],
) -> str:
    return apply_modules_for_section(
        section=section,
        base_text=base_text,
        selected_modules=selected_modules,
        modules_by_section=modules_by_section,
        defaults_by_section=defaults_by_section,
        module_params_by_section=module_params_by_section,
    )


def resolve_section_text(
    cache: Dict[Tuple, str],
    section: str,
    choice: str,
    variants: Dict[str, str],
    selected_modules: list,
    defaults_by_section: Dict[str, Dict[str, str]],
    module_params_by_section: Dict[str, Dict[str, Dict[str, str]]],
    modules_by_section: SectionModules,
) -> Tuple[str, Dict[Tuple, str]]:
    return _runtime.resolve_section_text(
        cache=cache,
        section=section,
        choice=choice,
        variants=variants,
        selected_modules=selected_modules,
        defaults_by_section=defaults_by_section,
        module_params_by_section=module_params_by_section,
        modules_by_section=modules_by_section,
        build_section_text_fn=build_section_text,
    )


def build_auto_conclusion(
    esophagus_choice: str,
    stomach_choice: str,
    duodenum_choice: str,
    selected_modules_by_section: Dict[str, list],
    modules_by_section: SectionModules,
    module_params_by_section: Dict[str, Dict[str, Dict[str, str]]],
) -> str:
    return build_conclusion_from_selections(
        es_choice=esophagus_choice,
        st_choice=stomach_choice,
        du_choice=duodenum_choice,
        selected_modules_by_section=selected_modules_by_section,
        modules_by_section=modules_by_section,
        module_params_by_section=module_params_by_section,
    )


def _normalize_conclusion_aliases(value) -> Dict[str, Dict[str, str]]:
    return _runtime.normalize_conclusion_aliases(value)


def _resolve_conclusion_choice(value: str, aliases: Mapping[str, str], require_opt_in: bool = False) -> str:
    return _runtime.resolve_conclusion_choice(
        value,
        aliases,
        normal_word=NORMAL_WORD,
        require_opt_in=require_opt_in,
    )


def build_protocol_conclusion_text(
    active_profile_id: str,
    visible_sections: Tuple[str, ...],
    section_choices: Mapping[str, str],
    selected_modules_by_section: Dict[str, list],
    modules_by_section: SectionModules,
    module_params_by_section: Dict[str, Dict[str, Dict[str, str]]],
    conclusion_aliases_by_section: Mapping[str, Dict[str, str]],
    conclusion_priority: Dict[str, int],
) -> str:
    return _runtime.build_protocol_conclusion_text(
        active_profile_id=active_profile_id,
        visible_sections=visible_sections,
        section_choices=section_choices,
        selected_modules_by_section=selected_modules_by_section,
        modules_by_section=modules_by_section,
        module_params_by_section=module_params_by_section,
        conclusion_aliases_by_section=conclusion_aliases_by_section,
        conclusion_priority=conclusion_priority,
        normal_word=NORMAL_WORD,
        default_if_all_normal=DEFAULT_CONCLUSION_IF_ALL_NORMAL,
        gastroscopy_profile_id=PROFILE_GASTROSCOPY,
        colonoscopy_profile_id=PROFILE_COLONOSCOPY,
        bronchoscopy_profile_id=PROFILE_BRONCHOSCOPY,
        build_auto_conclusion_fn=build_auto_conclusion,
        sanitize_priority_map_fn=sanitize_priority_map,
        split_conclusion_items_fn=split_conclusion_items,
        apply_conclusion_priority_fn=apply_conclusion_priority,
        join_conclusion_items_fn=join_conclusion_items,
    )

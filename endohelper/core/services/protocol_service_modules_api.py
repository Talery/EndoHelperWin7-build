from typing import Dict, List, Optional, Tuple

from endohelper.core.protocol_modules import ModuleDef
from endohelper.core.services import protocol_service_runtime as _runtime
from endohelper.core.services.protocol_service_assets_api import ModuleRowState, ProtocolAssets, SectionModules


def module_param_keys(module_def: Optional[ModuleDef]) -> Tuple[str, ...]:
    return _runtime.module_param_keys(module_def)


def extract_base_defaults(defaults_by_section: Dict[str, Dict[str, str]]) -> Dict[str, str]:
    return _runtime.extract_base_defaults(defaults_by_section)


def ensure_protocol_assets(value) -> ProtocolAssets:
    return _runtime.ensure_protocol_assets(value, ProtocolAssets)


def module_params_cache_key(module_params_for_section: Dict[str, Dict[str, str]]) -> Tuple:
    return _runtime.module_params_cache_key(module_params_for_section)


def build_section_cache_key(
    section: str,
    choice: str,
    selected_modules: List[str],
    base_text: str,
    defaults_for_section: Dict[str, str],
    module_params_for_section: Dict[str, Dict[str, str]],
) -> Tuple:
    return _runtime.build_section_cache_key(
        section=section,
        choice=choice,
        selected_modules=selected_modules,
        base_text=base_text,
        defaults_for_section=defaults_for_section,
        module_params_for_section=module_params_for_section,
    )


def has_cm_placeholder(text: str) -> bool:
    return _runtime.has_cm_placeholder(text)


def module_needs_cm(module_def: Optional[ModuleDef]) -> bool:
    return _runtime.module_needs_cm(module_def)


def module_label(name: str) -> str:
    return _runtime.module_label(name)


def update_module_params(
    params_by_section: Dict[str, Dict[str, Dict[str, str]]],
    section: str,
    module_name: str,
    param_key_or_value: str,
    param_value: Optional[str] = None,
) -> Dict[str, Dict[str, Dict[str, str]]]:
    return _runtime.update_module_params(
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
    module_is_insert_fn,
) -> List[ModuleRowState]:
    return _runtime.build_module_rows(
        module_defs=module_defs,
        preselected_modules=preselected_modules,
        module_params_for_section=module_params_for_section,
        row_state_type=ModuleRowState,
        module_is_insert_fn=module_is_insert_fn,
    )


def extract_selected_module_names(flags: Dict[str, bool]) -> List[str]:
    return _runtime.extract_selected_module_names(flags)

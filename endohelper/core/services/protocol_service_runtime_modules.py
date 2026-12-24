from __future__ import annotations

from typing import Callable, Dict, List, Optional, Tuple

from endohelper.core.protocol_modules import ModuleDef
from endohelper.core.services import protocol_service_runtime_common as _common

SectionModules = Tuple[
    Dict[str, ModuleDef],
    Dict[str, ModuleDef],
    Dict[str, ModuleDef],
]


def module_params_cache_key(module_params_for_section: Dict[str, Dict[str, str]]) -> Tuple:
    params = _common.as_dict(module_params_for_section)
    items = []
    for mod_name in sorted(params.keys(), key=lambda s: str(s).lower()):
        value = params.get(mod_name, {}) or {}
        if not isinstance(value, dict):
            value = {}
        pairs = tuple(sorted((key, str(val)) for key, val in value.items()))
        items.append((mod_name, pairs))
    return tuple(items)


def build_section_cache_key(
    section: str,
    choice: str,
    selected_modules: List[str],
    base_text: str,
    defaults_for_section: Dict[str, str],
    module_params_for_section: Dict[str, Dict[str, str]],
) -> Tuple:
    return (
        section,
        choice,
        tuple(selected_modules or []),
        base_text,
        tuple(sorted((_common.as_dict(defaults_for_section) or {}).items())),
        module_params_cache_key(module_params_for_section),
    )


def has_cm_placeholder(text: str) -> bool:
    return bool(_common.extract_cm_param_keys_from_text(text))


def module_needs_cm(module_def: Optional[ModuleDef]) -> bool:
    return bool(_common.module_param_keys(module_def))


def module_label(name: str) -> str:
    label = _common._CM_PARAM_RE.sub("", name or "")
    return " ".join(label.split()).strip()


def update_module_params(
    params_by_section: Dict[str, Dict[str, Dict[str, str]]],
    section: str,
    module_name: str,
    param_key_or_value: str,
    param_value: Optional[str] = None,
) -> Dict[str, Dict[str, Dict[str, str]]]:
    result = dict(params_by_section or {})
    section_params = dict(result.get(section) or {})
    module_params = dict(section_params.get(module_name) or {})

    if param_value is None:
        param_key = "cm"
        value = param_key_or_value
    else:
        param_key = str(param_key_or_value or "").strip().lower() or "cm"
        value = param_value

    value = str(value or "").strip()
    if value:
        module_params[param_key] = value
    else:
        module_params.pop(param_key, None)

    if module_params:
        section_params[module_name] = module_params
    else:
        section_params.pop(module_name, None)

    result[section] = section_params
    return result


def build_module_rows(
    module_defs: Dict[str, ModuleDef],
    preselected_modules: List[str],
    module_params_for_section: Dict[str, Dict[str, str]],
    *,
    row_state_type,
    module_is_insert_fn: Callable[[Optional[ModuleDef]], bool],
) -> List[object]:
    defs = _common.as_dict(module_defs)
    params = _common.as_dict(module_params_for_section)
    selected = set(preselected_modules or [])

    rows: List[object] = []
    for name in defs.keys():
        module_def = defs.get(name)
        param_keys = _common.module_param_keys(module_def)
        needs_cm = bool(param_keys)
        module_param_values = _common.as_dict(params.get(name))
        cm_value = ""
        if needs_cm:
            cm_value = str(module_param_values.get("cm") or "").strip()
        param_values = tuple(
            (param_key, str(module_param_values.get(param_key) or "").strip())
            for param_key in param_keys
        )
        rows.append(
            row_state_type(
                name=name,
                label=module_label(name),
                selected=(name in selected),
                needs_cm=needs_cm,
                cm_value=cm_value,
                param_keys=param_keys,
                param_values=param_values,
                is_insert=module_is_insert_fn(module_def),
            )
        )
    return rows


def extract_selected_module_names(flags: Dict[str, bool]) -> List[str]:
    out: List[str] = []
    for name, checked in (flags or {}).items():
        if bool(checked):
            out.append(name)
    return out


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
    cache_map = _common.as_dict(cache)
    variants_map = _common.as_dict(variants)
    defaults_map = _common.as_dict(defaults_by_section)
    params_map = _common.as_dict(module_params_by_section)

    base_text = str(variants_map.get(choice, "") or "")
    cache_key = build_section_cache_key(
        section=section,
        choice=choice,
        selected_modules=selected_modules,
        base_text=base_text,
        defaults_for_section=_common.as_dict(defaults_map.get(section)),
        module_params_for_section=_common.as_dict(params_map.get(section)),
    )

    cached = cache_map.get(cache_key)
    if isinstance(cached, str):
        return cached, cache_map

    text = build_section_text_fn(
        section=section,
        base_text=base_text,
        selected_modules=selected_modules,
        modules_by_section=modules_by_section,
        defaults_by_section=defaults_map,
        module_params_by_section=params_map,
    )
    cache_map[cache_key] = text
    return text, cache_map

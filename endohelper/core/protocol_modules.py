from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Tuple


@dataclass
class ModuleDef:
    name: str
    conclusion: str
    patches: List[Dict[str, Any]]


PATCH_OP_SET_FIELD = "set_field"
PATCH_OP_APPEND_FIELD = "append_field"
PATCH_OP_INSERT_TEXT = "insert_text"
PATCH_OP_INSERT_LEGACY = "insert"


def normalize_patch_op(op_value: Any) -> str:
    op = str(op_value or "").strip().lower()
    if op == PATCH_OP_INSERT_LEGACY:
        return PATCH_OP_INSERT_TEXT
    return op


DEFAULT_SECTION_MODULE_FILES = {
    "esophagus": "esophagus_modules.json",
    "stomach": "stomach_modules.json",
    "duodenum": "duodenum_modules.json",
}


def _normalize_module_files(section_module_files: Mapping[str, str]) -> Dict[str, str]:
    merged = dict(DEFAULT_SECTION_MODULE_FILES)
    raw = section_module_files if isinstance(section_module_files, Mapping) else {}
    for section in ("esophagus", "stomach", "duodenum"):
        filename = str(raw.get(section, "")).strip()
        if filename:
            merged[section] = filename
    return merged


def _read_json(path: str) -> Dict[str, Any]:
    # Read JSON safely and return {} on any error.
    if not path or not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as fh:
            raw = fh.read()
        if not raw.strip():
            return {}
        return json.loads(raw)
    except Exception:
        return {}


def load_modules_for_section(
    texts_dir: str,
    section: str,
    section_module_files: Mapping[str, str] = None,
) -> Dict[str, ModuleDef]:
    # Load module definitions for one section (esophagus/stomach/duodenum).
    names = _normalize_module_files(section_module_files)
    preferred_filename = names.get(section, DEFAULT_SECTION_MODULE_FILES.get(section, ""))
    path = os.path.join(texts_dir, preferred_filename)
    if not os.path.exists(path):
        fallback_filename = DEFAULT_SECTION_MODULE_FILES.get(section, "")
        if fallback_filename and fallback_filename != preferred_filename:
            fallback_path = os.path.join(texts_dir, fallback_filename)
            if os.path.exists(fallback_path):
                path = fallback_path
    data = _read_json(path)
    mods = (data.get("modules") or {}) if isinstance(data, dict) else {}

    out: Dict[str, ModuleDef] = {}
    if not isinstance(mods, dict):
        return out

    for name, m in mods.items():
        if not isinstance(m, dict):
            continue
        out[str(name).strip()] = ModuleDef(
            name=str(name).strip(),
            conclusion=str(m.get("conclusion") or "").strip(),
            patches=[p for p in (m.get("patches") or []) if isinstance(p, dict)],
        )
    return out


def load_all_modules(
    texts_dir: str,
    section_module_files: Mapping[str, str] = None,
) -> Tuple[Dict[str, ModuleDef], Dict[str, ModuleDef], Dict[str, ModuleDef]]:
    # Load module definitions for all supported sections.
    names = _normalize_module_files(section_module_files)
    return (
        load_modules_for_section(texts_dir, "esophagus", names),
        load_modules_for_section(texts_dir, "stomach", names),
        load_modules_for_section(texts_dir, "duodenum", names),
    )


# ---------------- template/fields engine ----------------
# Template placeholders: [CONTENT] and, for backward compatibility, {CONTENT}.
_VAR_RE = re.compile(r"\[([A-Z0-9_]+)\]|\{([A-Z0-9_]+)\}")
_PARAM_RE = re.compile(r"\[([A-Z0-9_]+)\]|\{([A-Z0-9_]+)\}", re.IGNORECASE)


def _apply_params_to_text(text: str, params: Dict[str, str]) -> str:
    out = text or ""
    if not params:
        return out

    values: Dict[str, str] = {}
    for key, val in params.items():
        norm_key = str(key or "").strip().lower()
        if not norm_key or val is None:
            continue
        v = str(val).strip()
        if not v:
            continue
        values[norm_key] = v

    if not values:
        return out

    def repl(match: re.Match) -> str:
        token = (match.group(1) or match.group(2) or "").strip().lower()
        if token in values:
            return values[token]
        return match.group(0)

    return _PARAM_RE.sub(repl, out)


def _extract_param_keys(text: str) -> List[str]:
    keys: List[str] = []
    for match in _PARAM_RE.finditer(str(text or "")):
        token = (match.group(1) or match.group(2) or "").strip().lower()
        if token and token not in keys:
            keys.append(token)
    return keys


def apply_modules_to_template(
    template: str,
    base_fields: Dict[str, str],
    selected_modules: List[str],
    module_defs: Dict[str, ModuleDef],
    module_params: Dict[str, Dict[str, str]] = None,
) -> str:
    """
    template: template text with [VARS] (and {VARS} for backward compatibility)
    base_fields: initial field values
    supported patch ops:
      - set_field: replace target field value
      - append_field: append value separated by ", " (without duplicates)
    """
    # Build resulting field values and inject them into the template.
    fields = dict(base_fields or {})

    for name in selected_modules or []:
        m = module_defs.get(name)
        if not m:
            continue

        params = (module_params or {}).get(name, {}) if module_params else {}
        for p in m.patches:
            op = normalize_patch_op(p.get("op"))
            key = str(p.get("field") or "").strip()
            if not key:
                continue

            if op == PATCH_OP_SET_FIELD:
                raw = str(p.get("value") or "").strip()
                fields[key] = _apply_params_to_text(raw, params).strip()

            elif op == PATCH_OP_APPEND_FIELD:
                raw = str(p.get("value") or "").strip()
                add = _apply_params_to_text(raw, params).strip()
                if not add:
                    continue
                cur = str(fields.get(key, "") or "").strip()
                if not cur:
                    fields[key] = add
                else:
                    if add not in cur:
                        fields[key] = cur + ", " + add

    def repl(m: re.Match) -> str:
        # Return field value for the matched placeholder.
        k = m.group(1) or m.group(2)
        return str(fields.get(k, "") or "")

    rendered = _VAR_RE.sub(repl, template or "")
    rendered = re.sub(r"\s+([,.;:!?])", r"\1", rendered)
    rendered = re.sub(r"\n{3,}", "\n\n", rendered).strip()
    return rendered


def module_is_insert(module_def: ModuleDef) -> bool:
    if not module_def:
        return False
    for patch in module_def.patches or []:
        op = normalize_patch_op((patch or {}).get("op"))
        if op == PATCH_OP_INSERT_TEXT:
            return True
    return False


def module_insert_text(module_def: ModuleDef, module_params: Dict[str, str] = None) -> str:
    if not module_def:
        return ""
    params = module_params if isinstance(module_params, dict) else {}
    parts: List[str] = []
    for patch in module_def.patches or []:
        op = normalize_patch_op((patch or {}).get("op"))
        if op != PATCH_OP_INSERT_TEXT:
            continue
        value = _apply_params_to_text(str((patch or {}).get("value") or ""), params).strip()
        if value:
            parts.append(value)
    if not parts:
        return ""
    return "\n".join(parts)


def build_conclusion_from_modules(
    selected_modules_by_section: Dict[str, List[str]],
    module_defs_by_section: Dict[str, Dict[str, ModuleDef]],
    module_params_by_section: Dict[str, Dict[str, Dict[str, str]]] = None,
) -> List[str]:
    # Build deduplicated conclusion items from selected modules.
    order = ["esophagus", "stomach", "duodenum"]
    seen = set()
    out: List[str] = []

    for sec in order:
        names = selected_modules_by_section.get(sec) or []
        defs = module_defs_by_section.get(sec) or {}
        for n in names:
            md = defs.get(n)
            if md is None:
                label_template = str(n or "").strip()
            else:
                label_template = str(md.conclusion or "").strip()
            label = label_template
            if md and module_params_by_section:
                params = (module_params_by_section.get(sec) or {}).get(n, {})
                label = _apply_params_to_text(label, params).strip()
                used_param_keys = set(_extract_param_keys(label_template))
                txt_suffix_parts: List[str] = []
                for key, raw_value in (params or {}).items():
                    norm_key = str(key or "").strip().lower()
                    if not norm_key.startswith("txt") or norm_key in used_param_keys:
                        continue
                    value = str(raw_value or "").strip()
                    if value:
                        txt_suffix_parts.append(value)
                if txt_suffix_parts:
                    label = (label + " " + " ".join(txt_suffix_parts)).strip()
            if not label:
                continue
            key = label.lower()
            if key in seen:
                continue
            seen.add(key)
            out.append(label)

    return out


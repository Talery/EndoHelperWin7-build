from __future__ import annotations

import json
import os
from typing import Dict, List, Mapping

from endohelper.core.protocol_modules import (
    apply_modules_to_template,
    build_conclusion_from_modules,
    load_all_modules,
)

DEFAULT_CONCLUSION_IF_ALL_NORMAL = "Органической патологии не выявлено."
NORMAL_WORD = "Норма"
DEFAULT_SECTION_TEMPLATE_FILES = {
    "esophagus": "esophagus.txt",
    "stomach": "stomach.txt",
    "duodenum": "duodenum.txt",
}
CONCLUSION_ALIASES_FILE = "conclusion_aliases.json"


def _normalize_template_files(section_template_files: Mapping[str, str]) -> Dict[str, str]:
    merged = dict(DEFAULT_SECTION_TEMPLATE_FILES)
    raw = section_template_files if isinstance(section_template_files, Mapping) else {}
    for section in ("esophagus", "stomach", "duodenum"):
        filename = str(raw.get(section, "")).strip()
        if filename:
            merged[section] = filename
    return merged


# ---------- TXT VARIANTS ([CONTENT], etc.) ----------

def load_variants(txt_path: str) -> Dict[str, str]:
    if not txt_path or not os.path.exists(txt_path):
        return {}

    with open(txt_path, "r", encoding="utf-8") as f:
        text = f.read()
    if not text.strip():
        return {}

    result: Dict[str, str] = {}
    i = 0
    n = len(text)

    while i < n:
        j = text.find(" - {", i)
        if j == -1:
            break

        line_start = text.rfind("\n", 0, j)
        line_start = line_start + 1 if line_start != -1 else 0
        title = text[line_start:j].strip()

        body_start = j + len(" - {")
        k = body_start
        depth = 1

        while k < n and depth > 0:
            if text[k] == "{":
                depth += 1
            elif text[k] == "}":
                depth -= 1
            k += 1

        if depth != 0:
            break

        body = text[body_start : k - 1].strip()
        if title:
            result[title] = body

        i = k

    return result


def choose_default(variants: Dict[str, str]) -> str:
    if NORMAL_WORD in variants:
        return NORMAL_WORD
    return next(iter(variants.keys()), "")


def _load_variants_for_section(
    texts_dir: str,
    section: str,
    section_template_files: Mapping[str, str],
) -> Dict[str, str]:
    names = _normalize_template_files(section_template_files)
    preferred_filename = names.get(section, DEFAULT_SECTION_TEMPLATE_FILES[section])
    preferred_path = os.path.join(texts_dir, preferred_filename)
    if os.path.exists(preferred_path):
        return load_variants(preferred_path)

    # Backward compatibility: use canonical filename if profile-specific file is absent.
    fallback_filename = DEFAULT_SECTION_TEMPLATE_FILES[section]
    if preferred_filename != fallback_filename:
        fallback_path = os.path.join(texts_dir, fallback_filename)
        if os.path.exists(fallback_path):
            return load_variants(fallback_path)
    return {}


def load_all_variants(texts_dir: str, section_template_files: Mapping[str, str] = None):
    names = _normalize_template_files(section_template_files)
    return (
        _load_variants_for_section(texts_dir, "esophagus", names),
        _load_variants_for_section(texts_dir, "stomach", names),
        _load_variants_for_section(texts_dir, "duodenum", names),
    )


# ---------- DEFAULT FIELDS ----------

def load_defaults(texts_dir: str) -> Dict[str, Dict[str, str]]:
    path = os.path.join(texts_dir, "defaults.json")
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _normalize_conclusion_aliases(data) -> Dict[str, Dict[str, str]]:
    raw = data if isinstance(data, dict) else {}
    normalized: Dict[str, Dict[str, str]] = {}
    for section in ("esophagus", "stomach", "duodenum"):
        section_map = raw.get(section, {})
        if not isinstance(section_map, dict):
            continue
        out: Dict[str, str] = {}
        for raw_key, raw_alias in section_map.items():
            key = str(raw_key or "").strip()
            if not key:
                continue
            alias = str(raw_alias or "").strip()
            if not alias:
                continue
            out[key] = alias
        if out:
            normalized[section] = out
    return normalized


def load_conclusion_aliases(texts_dir: str) -> Dict[str, Dict[str, str]]:
    path = os.path.join(texts_dir, CONCLUSION_ALIASES_FILE)
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            payload = json.load(f)
    except Exception:
        return {}
    return _normalize_conclusion_aliases(payload)


# ---------- VARIANTS + MODULES ----------

def load_all_variants_and_modules(
    texts_dir: str,
    section_template_files: Mapping[str, str] = None,
    section_module_files: Mapping[str, str] = None,
):
    variants = load_all_variants(texts_dir, section_template_files=section_template_files)
    modules = load_all_modules(texts_dir, section_module_files=section_module_files)
    defaults = load_defaults(texts_dir)
    return variants, modules, defaults


def apply_modules_for_section(
    section: str,
    base_text: str,
    selected_modules: List[str],
    modules_by_section,
    defaults_by_section: Dict[str, Dict[str, str]],
    module_params_by_section: Dict[str, Dict[str, Dict[str, str]]] = None,
) -> str:
    sec_defs = {
        "esophagus": modules_by_section[0],
        "stomach": modules_by_section[1],
        "duodenum": modules_by_section[2],
    }.get(section, {})

    base_fields = defaults_by_section.get(section, {})
    params = (module_params_by_section or {}).get(section, {})
    return apply_modules_to_template(base_text or "", base_fields, selected_modules or [], sec_defs, params)


# ---------- CONCLUSION ----------

def build_conclusion_from_selections(
    es_choice: str,
    st_choice: str,
    du_choice: str,
    selected_modules_by_section: Dict[str, List[str]],
    modules_by_section,
    module_params_by_section: Dict[str, Dict[str, Dict[str, str]]] = None,
) -> str:
    def is_normal(v: str) -> bool:
        return (v or "").strip().lower() == NORMAL_WORD.lower()

    base_parts: List[str] = []
    for v in (es_choice, st_choice, du_choice):
        if v and not is_normal(v):
            base_parts.append(v)

    defs_by_section = {
        "esophagus": modules_by_section[0],
        "stomach": modules_by_section[1],
        "duodenum": modules_by_section[2],
    }

    module_parts = build_conclusion_from_modules(
        selected_modules_by_section or {},
        defs_by_section,
        module_params_by_section or {},
    )

    if (
        es_choice
        and st_choice
        and du_choice
        and is_normal(es_choice)
        and is_normal(st_choice)
        and is_normal(du_choice)
        and not any(selected_modules_by_section.values())
    ):
        return DEFAULT_CONCLUSION_IF_ALL_NORMAL

    parts = [p for p in (base_parts + module_parts) if p]
    if not parts:
        return ""

    text = ". ".join(parts).strip()
    return text if text.endswith(".") else text + "."

from __future__ import annotations

from typing import Dict, Mapping, Tuple

from endohelper.features import is_enabled
from endohelper.core.services.profile_service import (
    DEFAULT_PROFILE_ID,
    DEFAULT_SECTION_MODULE_FILES,
    DEFAULT_SECTION_TEMPLATE_FILES,
    GASTRO_TEXTS_DIR,
    PROFILE_BRONCHOSCOPY,
    PROFILE_COLONOSCOPY,
    PROFILE_GASTROSCOPY,
    PROFILE_OPERATION,
    ProfileSpec,
    SECTION_KEYS,
)

_PROFILES: Dict[str, ProfileSpec] = {
    PROFILE_GASTROSCOPY: ProfileSpec(
        profile_id=PROFILE_GASTROSCOPY,
        button_label="Гастроскопия",
        mode_kind="endoscopy",
        protocol_title="Текст гастроскопического протокола",
        settings_file="settings.json",
        replacements_file="replacements.json",
        texts_dir_name=GASTRO_TEXTS_DIR,
        visible_sections=("esophagus", "stomach", "duodenum"),
        section_titles={
            "esophagus": "Пищевод",
            "stomach": "Желудок",
            "duodenum": "ДПК",
        },
        section_placeholders={
            "esophagus": "EsophagusText",
            "stomach": "StomachText",
            "duodenum": "DuodenumText",
        },
        section_template_files=dict(DEFAULT_SECTION_TEMPLATE_FILES),
        section_module_files=dict(DEFAULT_SECTION_MODULE_FILES),
    ),
    PROFILE_COLONOSCOPY: ProfileSpec(
        profile_id=PROFILE_COLONOSCOPY,
        button_label="Колоноскопия",
        mode_kind="endoscopy",
        protocol_title="Текст колоноскопического протокола",
        settings_file="settings_colonoscopy.json",
        replacements_file="replacements_colonoscopy.json",
        texts_dir_name="protocol_texts_colonoscopy",
        visible_sections=("esophagus", "stomach", "duodenum"),
        section_titles={
            "esophagus": "Прямая кишка",
            "stomach": "Ободочная кишка",
            "duodenum": "Терминальный отдел",
        },
        section_placeholders={
            "esophagus": "RectumText",
            "stomach": "ColonText",
            "duodenum": ("IleumText", "TerminalSectionText"),
        },
        section_template_files={
            "esophagus": "rectum.txt",
            "stomach": "colon.txt",
            "duodenum": "terminal_section.txt",
        },
        section_module_files={
            "esophagus": "rectum_modules.json",
            "stomach": "colon_modules.json",
            "duodenum": "terminal_section_modules.json",
        },
    ),
    PROFILE_BRONCHOSCOPY: ProfileSpec(
        profile_id=PROFILE_BRONCHOSCOPY,
        button_label="Бронхоскопия",
        mode_kind="endoscopy",
        protocol_title="Текст бронхоскопического протокола",
        settings_file="settings_bronchoscopy.json",
        replacements_file="replacements_bronchoscopy.json",
        texts_dir_name="protocol_texts_bronchoscopy",
        visible_sections=("esophagus", "stomach"),
        section_titles={
            "esophagus": "Трахея",
            "stomach": "Главные и сегментарные бронхи",
            "duodenum": "",
        },
        section_placeholders={
            "esophagus": "TracheaText",
            "stomach": ("BronchiText", "MainBronchiText", "SegmentalBronchiText"),
            "duodenum": (),
        },
        section_template_files={
            "esophagus": "trachea.txt",
            "stomach": "main_segmental_bronchi.txt",
            "duodenum": "duodenum.txt",
        },
        section_module_files={
            "esophagus": "trachea_modules.json",
            "stomach": "main_segmental_bronchi_modules.json",
            "duodenum": "duodenum_modules.json",
        },
    ),
    PROFILE_OPERATION: ProfileSpec(
        profile_id=PROFILE_OPERATION,
        button_label="Операция",
        mode_kind="operation",
        protocol_title="Операционный протокол",
        settings_file="settings_operation.json",
        replacements_file="replacements_operation.json",
        texts_dir_name="protocol_texts_operation",
        visible_sections=(),
        section_titles={
            "esophagus": "",
            "stomach": "",
            "duodenum": "",
        },
        section_placeholders={
            "esophagus": (),
            "stomach": (),
            "duodenum": (),
        },
        section_template_files=dict(DEFAULT_SECTION_TEMPLATE_FILES),
        section_module_files=dict(DEFAULT_SECTION_MODULE_FILES),
    ),
}

_PROFILE_ORDER = (
    PROFILE_GASTROSCOPY,
    PROFILE_COLONOSCOPY,
    PROFILE_BRONCHOSCOPY,
    PROFILE_OPERATION,
)


def available_profile_ids() -> Tuple[str, ...]:
    out = []
    for profile_id in _PROFILE_ORDER:
        if is_enabled(f"profile_{profile_id}"):
            out.append(profile_id)
    return tuple(out)


def _fallback_profile_id() -> str:
    available = available_profile_ids()
    if available:
        return available[0]
    return DEFAULT_PROFILE_ID


def iter_profiles() -> Tuple[ProfileSpec, ...]:
    ids = available_profile_ids()
    if not ids:
        ids = _PROFILE_ORDER
    return tuple(_PROFILES[pid] for pid in ids)


def normalize_profile_id(profile_id: str) -> str:
    value = str(profile_id or "").strip().lower()
    available = set(available_profile_ids())
    if value in _PROFILES and (not available or value in available):
        return value
    return _fallback_profile_id()


def get_profile(profile_id: str) -> ProfileSpec:
    return _PROFILES[normalize_profile_id(profile_id)]


def normalize_section_template_files(section_template_files: Mapping[str, str]) -> Dict[str, str]:
    merged = dict(DEFAULT_SECTION_TEMPLATE_FILES)
    raw = section_template_files if isinstance(section_template_files, Mapping) else {}
    for section in SECTION_KEYS:
        filename = str(raw.get(section, "")).strip()
        if filename:
            merged[section] = filename
    return merged


def resolve_section_template_files(profile_id: str) -> Dict[str, str]:
    spec = get_profile(profile_id)
    return normalize_section_template_files(spec.section_template_files)


def normalize_section_module_files(section_module_files: Mapping[str, str]) -> Dict[str, str]:
    merged = dict(DEFAULT_SECTION_MODULE_FILES)
    raw = section_module_files if isinstance(section_module_files, Mapping) else {}
    for section in SECTION_KEYS:
        filename = str(raw.get(section, "")).strip()
        if filename:
            merged[section] = filename
    return merged


def resolve_section_module_files(profile_id: str) -> Dict[str, str]:
    spec = get_profile(profile_id)
    return normalize_section_module_files(spec.section_module_files)

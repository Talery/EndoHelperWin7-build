from typing import Dict, List, Mapping, Optional, Sequence, Tuple

SECTIONS = ["esophagus", "stomach", "duodenum"]

DEFAULT_SECTION_TEMPLATE_FILE = {
    "esophagus": "esophagus.txt",
    "stomach": "stomach.txt",
    "duodenum": "duodenum.txt",
}
# Backward-compatible alias for older imports.
SECTION_TO_TEMPLATE_FILE = dict(DEFAULT_SECTION_TEMPLATE_FILE)
DEFAULT_SECTION_MODULE_FILE = {
    "esophagus": "esophagus_modules.json",
    "stomach": "stomach_modules.json",
    "duodenum": "duodenum_modules.json",
}
# Backward-compatible alias for older imports.
SECTION_TO_MODULE_FILE = dict(DEFAULT_SECTION_MODULE_FILE)

TEMPLATE_FILES = [DEFAULT_SECTION_TEMPLATE_FILE[section] for section in SECTIONS]
MODULE_FILES = [DEFAULT_SECTION_MODULE_FILE[section] for section in SECTIONS]
DEFAULTS_FILE = "defaults.json"
CONCLUSION_ALIASES_FILE = "conclusion_aliases.json"

DEFAULT_SECTION_TITLES = {
    "esophagus": "Пищевод",
    "stomach": "Желудок",
    "duodenum": "ДПК",
}

TAB_TEMPLATES_ID = "Шаблоны"
TAB_MODULES_ID = "Модули"
TAB_DEFAULTS_ID = "Defaults"
TAB_REPLACEMENTS_ID = "Замены"


def _normalize_titles(section_titles: Optional[Mapping[str, str]]) -> Dict[str, str]:
    merged = dict(DEFAULT_SECTION_TITLES)
    raw = section_titles if isinstance(section_titles, Mapping) else {}
    for section in SECTIONS:
        title = str(raw.get(section, "")).strip()
        if title:
            merged[section] = title
    return merged


def _normalize_template_files(section_template_files: Optional[Mapping[str, str]]) -> Dict[str, str]:
    merged = dict(DEFAULT_SECTION_TEMPLATE_FILE)
    raw = section_template_files if isinstance(section_template_files, Mapping) else {}
    for section in SECTIONS:
        filename = str(raw.get(section, "")).strip()
        if filename:
            merged[section] = filename
    return merged


def _normalize_module_files(section_module_files: Optional[Mapping[str, str]]) -> Dict[str, str]:
    merged = dict(DEFAULT_SECTION_MODULE_FILE)
    raw = section_module_files if isinstance(section_module_files, Mapping) else {}
    for section in SECTIONS:
        filename = str(raw.get(section, "")).strip()
        if filename:
            merged[section] = filename
    return merged


def normalize_sections(visible_sections: Optional[Sequence[str]]) -> List[str]:
    out: List[str] = []
    for raw in visible_sections or []:
        section = str(raw or "").strip()
        if section in SECTIONS and section not in out:
            out.append(section)
    return out if out else list(SECTIONS)


def section_for_template_file(
    filename: str,
    section_template_files: Optional[Mapping[str, str]] = None,
) -> str:
    target = str(filename or "").strip().lower()
    files = _normalize_template_files(section_template_files)
    for section, mapped_file in files.items():
        if mapped_file.lower() == target:
            return section
    return ""


def section_for_module_file(
    filename: str,
    section_module_files: Optional[Mapping[str, str]] = None,
) -> str:
    target = str(filename or "").strip().lower()
    files = _normalize_module_files(section_module_files)
    for section, mapped_file in files.items():
        if mapped_file.lower() == target:
            return section
    return ""


def template_file_options(
    section_titles: Optional[Mapping[str, str]] = None,
    visible_sections: Optional[Sequence[str]] = None,
    section_template_files: Optional[Mapping[str, str]] = None,
) -> List[Tuple[str, str]]:
    titles = _normalize_titles(section_titles)
    files = _normalize_template_files(section_template_files)
    options: List[Tuple[str, str]] = []
    for section in normalize_sections(visible_sections):
        filename = files[section]
        label = f"{titles.get(section, section)} ({filename})"
        options.append((label, filename))
    return options


def module_file_options(
    section_titles: Optional[Mapping[str, str]] = None,
    visible_sections: Optional[Sequence[str]] = None,
    section_module_files: Optional[Mapping[str, str]] = None,
) -> List[Tuple[str, str]]:
    titles = _normalize_titles(section_titles)
    files = _normalize_module_files(section_module_files)
    options: List[Tuple[str, str]] = []
    for section in normalize_sections(visible_sections):
        filename = files[section]
        label = f"{titles.get(section, section)} ({filename})"
        options.append((label, filename))
    return options


def defaults_section_options(
    section_titles: Optional[Mapping[str, str]] = None,
    visible_sections: Optional[Sequence[str]] = None,
) -> List[Tuple[str, str]]:
    titles = _normalize_titles(section_titles)
    options: List[Tuple[str, str]] = []
    for section in normalize_sections(visible_sections):
        options.append((titles.get(section, section), section))
    return options


def template_files_for_sections(
    visible_sections: Optional[Sequence[str]] = None,
    section_template_files: Optional[Mapping[str, str]] = None,
) -> List[str]:
    files = _normalize_template_files(section_template_files)
    return [files[section] for section in normalize_sections(visible_sections)]


def module_files_for_sections(
    visible_sections: Optional[Sequence[str]] = None,
    section_module_files: Optional[Mapping[str, str]] = None,
) -> List[str]:
    files = _normalize_module_files(section_module_files)
    return [files[section] for section in normalize_sections(visible_sections)]


def section_title(section: str, section_titles: Optional[Mapping[str, str]] = None) -> str:
    titles = _normalize_titles(section_titles)
    key = str(section or "").strip()
    return titles.get(key, key)

from dataclasses import dataclass
from typing import Mapping, Tuple, Union

PROFILE_GASTROSCOPY = "gastroscopy"
PROFILE_COLONOSCOPY = "colonoscopy"
PROFILE_BRONCHOSCOPY = "bronchoscopy"
PROFILE_OPERATION = "operation"
DEFAULT_PROFILE_ID = PROFILE_GASTROSCOPY
GASTRO_TEXTS_DIR = "protocol_texts_gastroscopy"
LEGACY_GASTRO_TEXTS_DIR = "protocol_texts"
PROFILES_DIR_NAME = "profiles"
PROFILE_SETTINGS_FILE = "settings.json"
PROFILE_REPLACEMENTS_FILE = "replacements.json"

SectionPlaceholderAliases = Union[str, Tuple[str, ...]]
SECTION_KEYS = ("esophagus", "stomach", "duodenum")
DEFAULT_SECTION_TEMPLATE_FILES = {
    "esophagus": "esophagus.txt",
    "stomach": "stomach.txt",
    "duodenum": "duodenum.txt",
}
DEFAULT_SECTION_MODULE_FILES = {
    "esophagus": "esophagus_modules.json",
    "stomach": "stomach_modules.json",
    "duodenum": "duodenum_modules.json",
}


@dataclass(frozen=True)
class ProfileSpec:
    profile_id: str
    button_label: str
    mode_kind: str
    protocol_title: str
    settings_file: str
    replacements_file: str
    texts_dir_name: str
    visible_sections: Tuple[str, ...]
    section_titles: Mapping[str, str]
    section_placeholders: Mapping[str, SectionPlaceholderAliases]
    section_template_files: Mapping[str, str]
    section_module_files: Mapping[str, str]


@dataclass(frozen=True)
class ProfilePaths:
    settings_path: str
    replacements_path: str


from endohelper.core.services import profile_service_paths as _paths
from endohelper.core.services import profile_service_specs as _specs

available_profile_ids = _specs.available_profile_ids
iter_profiles = _specs.iter_profiles
normalize_profile_id = _specs.normalize_profile_id
get_profile = _specs.get_profile
normalize_section_template_files = _specs.normalize_section_template_files
resolve_section_template_files = _specs.resolve_section_template_files
normalize_section_module_files = _specs.normalize_section_module_files
resolve_section_module_files = _specs.resolve_section_module_files
resolve_profile_paths = _paths.resolve_profile_paths
resolve_legacy_profile_paths = _paths.resolve_legacy_profile_paths
ensure_profile_storage_paths = _paths.ensure_profile_storage_paths

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

BUNDLE_SCHEMA_VERSION = 1
BUNDLE_MANIFEST_PATH = "manifest.json"
PROFILE_BUNDLE_EXT = ".ehprofile.zip"
ALL_PROFILES_BUNDLE_EXT = ".ehbundle.zip"

IMPORT_MODE_MERGE = "merge"
IMPORT_MODE_REPLACE = "replace"

IMPORT_SCOPE_SETTINGS = "settings"
IMPORT_SCOPE_REPLACEMENTS = "replacements"
IMPORT_SCOPE_TEXTS = "texts"
IMPORT_SCOPE_DOC_ASSETS = "doc_assets"
IMPORT_SCOPES_DEFAULT = (
    IMPORT_SCOPE_SETTINGS,
    IMPORT_SCOPE_REPLACEMENTS,
    IMPORT_SCOPE_TEXTS,
    IMPORT_SCOPE_DOC_ASSETS,
)


@dataclass(frozen=True)
class BundleExportResult:
    bundle_path: str
    profile_ids: Tuple[str, ...]
    files_count: int


@dataclass(frozen=True)
class BundleImportResult:
    bundle_path: str
    profile_ids: Tuple[str, ...]
    files_count: int
    mode: str


@dataclass(frozen=True)
class ProfileImportPreview:
    profile_id: str
    settings_added: int
    settings_updated: int
    settings_removed: int
    replacements_added: int
    replacements_updated: int
    replacements_removed: int
    texts_added: int
    texts_updated: int
    texts_removed: int


@dataclass(frozen=True)
class ImportDiffRow:
    profile_id: str
    scope: str
    key: str
    action: str
    current_value: str
    incoming_value: str


@dataclass(frozen=True)
class BundleImportPreview:
    bundle_path: str
    profile_ids: Tuple[str, ...]
    mode: str
    profile_previews: Tuple[ProfileImportPreview, ...]
    diff_rows: Tuple[ImportDiffRow, ...]
    doc_files_count: int

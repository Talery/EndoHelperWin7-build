from __future__ import annotations

from typing import Optional, Sequence

from endohelper.core.services import bundle_common as _common
from endohelper.core.services import bundle_diff as _bundle_diff
from endohelper.core.services import bundle_export as _bundle_export
from endohelper.core.services import bundle_import as _bundle_import

BUNDLE_SCHEMA_VERSION = _common.BUNDLE_SCHEMA_VERSION
BUNDLE_MANIFEST_PATH = _common.BUNDLE_MANIFEST_PATH
PROFILE_BUNDLE_EXT = _common.PROFILE_BUNDLE_EXT
ALL_PROFILES_BUNDLE_EXT = _common.ALL_PROFILES_BUNDLE_EXT

IMPORT_MODE_MERGE = _common.IMPORT_MODE_MERGE
IMPORT_MODE_REPLACE = _common.IMPORT_MODE_REPLACE

IMPORT_SCOPE_SETTINGS = _common.IMPORT_SCOPE_SETTINGS
IMPORT_SCOPE_REPLACEMENTS = _common.IMPORT_SCOPE_REPLACEMENTS
IMPORT_SCOPE_TEXTS = _common.IMPORT_SCOPE_TEXTS
IMPORT_SCOPE_DOC_ASSETS = _common.IMPORT_SCOPE_DOC_ASSETS
IMPORT_SCOPES_DEFAULT = _common.IMPORT_SCOPES_DEFAULT

BundleExportResult = _common.BundleExportResult
BundleImportResult = _common.BundleImportResult
ProfileImportPreview = _common.ProfileImportPreview
ImportDiffRow = _common.ImportDiffRow
BundleImportPreview = _common.BundleImportPreview

# Compatibility aliases for tests and legacy monkeypatching.
_ImportTransaction = _common._ImportTransaction
_save_settings_payload = _common._save_settings_payload
_save_replacements_payload = _common._save_replacements_payload


def build_bundle_default_filename(profile_id: Optional[str] = None) -> str:
    return _bundle_export.build_bundle_default_filename(profile_id=profile_id)


def export_profiles_bundle(
    app_dir: str,
    destination_path: str,
    profile_ids: Sequence[str],
    include_doc_templates: bool = False,
) -> BundleExportResult:
    return _bundle_export.export_profiles_bundle(
        app_dir=app_dir,
        destination_path=destination_path,
        profile_ids=profile_ids,
        include_doc_templates=include_doc_templates,
    )


def export_profile_bundle(
    app_dir: str,
    profile_id: str,
    destination_path: str,
    include_doc_templates: bool = False,
) -> BundleExportResult:
    return _bundle_export.export_profile_bundle(
        app_dir=app_dir,
        profile_id=profile_id,
        destination_path=destination_path,
        include_doc_templates=include_doc_templates,
    )


def export_all_profiles_bundle(
    app_dir: str,
    destination_path: str,
    include_doc_templates: bool = False,
) -> BundleExportResult:
    return _bundle_export.export_all_profiles_bundle(
        app_dir=app_dir,
        destination_path=destination_path,
        include_doc_templates=include_doc_templates,
    )


def preview_profiles_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = IMPORT_MODE_MERGE,
) -> BundleImportPreview:
    return _bundle_import.preview_profiles_bundle(
        app_dir=app_dir,
        bundle_path=bundle_path,
        mode=mode,
    )


def preview_profile_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = IMPORT_MODE_MERGE,
) -> BundleImportPreview:
    return _bundle_import.preview_profile_bundle(
        app_dir=app_dir,
        bundle_path=bundle_path,
        mode=mode,
    )


def build_import_preview_lines(preview: BundleImportPreview):
    return _bundle_diff.build_import_preview_lines(preview)


def import_profiles_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = IMPORT_MODE_MERGE,
    include_scopes: Optional[Sequence[str]] = None,
) -> BundleImportResult:
    # Keep private monkeypatch hooks in the facade module effective.
    _common._save_settings_payload = _save_settings_payload
    _common._save_replacements_payload = _save_replacements_payload
    return _bundle_import.import_profiles_bundle(
        app_dir=app_dir,
        bundle_path=bundle_path,
        mode=mode,
        include_scopes=include_scopes,
    )


def import_profile_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = IMPORT_MODE_MERGE,
    include_scopes: Optional[Sequence[str]] = None,
) -> BundleImportResult:
    return import_profiles_bundle(
        app_dir=app_dir,
        bundle_path=bundle_path,
        mode=mode,
        include_scopes=include_scopes,
    )

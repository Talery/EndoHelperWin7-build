from __future__ import annotations

from typing import List, Optional, Sequence

from endohelper.config.replacements_store import (
    load_replacements_payload,
    normalize_replacements_payload,
)
from endohelper.config.settings_store import load_settings, normalize_settings
from endohelper.core.services import bundle_common_export_runtime as _export_runtime
from endohelper.core.services import bundle_common_import_runtime as _import_runtime
from endohelper.core.services import bundle_common_preview_runtime as _preview_runtime
from endohelper.core.services.bundle_common_manifest_api import (
    _ImportTransaction,
    _RollbackEntry,
    _blob_signature,
    _build_diff_rows_from_flat_maps,
    _build_manifest_files,
    _build_profile_import_preview,
    _bundle_paths_for_profile,
    _collect_existing_text_files,
    _collect_existing_text_signatures,
    _dedupe_profile_ids,
    _diff_flat_maps,
    _display_value,
    _extract_member_rel_path,
    _flatten_mapping_for_diff,
    _flatten_replacements_for_diff,
    _import_texts_from_bundle,
    _iter_bundle_members,
    _iter_files_recursive,
    _known_profile_ids,
    _json_bytes,
    _load_bundle_profile_rows,
    _load_json_from_bundle,
    _merge_replacements,
    _normalize_import_mode,
    _normalize_import_scopes,
    _now_utc_iso,
    _read_manifest,
    _resolve_safe_target_path,
    _sanitize_relative_archive_path,
    _save_replacements_payload,
    _save_settings_payload,
    _sha256_bytes,
    _shorten_text,
    _to_archive_path,
    _validate_manifest,
)
from endohelper.core.services.bundle_common_models import (
    ALL_PROFILES_BUNDLE_EXT,
    BUNDLE_MANIFEST_PATH,
    BUNDLE_SCHEMA_VERSION,
    IMPORT_MODE_MERGE,
    IMPORT_MODE_REPLACE,
    IMPORT_SCOPES_DEFAULT,
    IMPORT_SCOPE_DOC_ASSETS,
    IMPORT_SCOPE_REPLACEMENTS,
    IMPORT_SCOPE_SETTINGS,
    IMPORT_SCOPE_TEXTS,
    PROFILE_BUNDLE_EXT,
    BundleExportResult,
    BundleImportPreview,
    BundleImportResult,
    ImportDiffRow,
    ProfileImportPreview,
)
from endohelper.core.services.profile_service import (
    ensure_profile_storage_paths,
    get_profile,
    iter_profiles,
)


def build_bundle_default_filename(profile_id: Optional[str] = None) -> str:
    return _export_runtime.build_bundle_default_filename(profile_id=profile_id)


def export_profiles_bundle(
    app_dir: str,
    destination_path: str,
    profile_ids: Sequence[str],
    include_doc_templates: bool = False,
) -> BundleExportResult:
    return _export_runtime.export_profiles_bundle(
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
    return _export_runtime.export_profile_bundle(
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
    return _export_runtime.export_all_profiles_bundle(
        app_dir=app_dir,
        destination_path=destination_path,
        include_doc_templates=include_doc_templates,
    )


def preview_profiles_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = IMPORT_MODE_MERGE,
) -> BundleImportPreview:
    return _preview_runtime.preview_profiles_bundle(
        app_dir=app_dir,
        bundle_path=bundle_path,
        mode=mode,
    )


def preview_profile_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = IMPORT_MODE_MERGE,
) -> BundleImportPreview:
    return _preview_runtime.preview_profile_bundle(
        app_dir=app_dir,
        bundle_path=bundle_path,
        mode=mode,
    )


def build_import_preview_lines(preview: BundleImportPreview) -> List[str]:
    return _preview_runtime.build_import_preview_lines(preview)


def import_profiles_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = IMPORT_MODE_MERGE,
    include_scopes: Optional[Sequence[str]] = None,
) -> BundleImportResult:
    return _import_runtime.import_profiles_bundle(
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
    return _import_runtime.import_profile_bundle(
        app_dir=app_dir,
        bundle_path=bundle_path,
        mode=mode,
        include_scopes=include_scopes,
    )

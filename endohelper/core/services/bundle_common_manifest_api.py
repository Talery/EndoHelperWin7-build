from __future__ import annotations

import zipfile
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from endohelper.core.services import bundle_common_preview_runtime as _preview_runtime
from endohelper.core.services import bundle_common_support as _support
from endohelper.core.services.bundle_common_models import (
    BUNDLE_MANIFEST_PATH,
    BUNDLE_SCHEMA_VERSION,
    IMPORT_SCOPES_DEFAULT,
    ImportDiffRow,
    ProfileImportPreview,
)

_RollbackEntry = _support._RollbackEntry
_ImportTransaction = _support._ImportTransaction
_known_profile_ids = _support._known_profile_ids
_to_archive_path = _support._to_archive_path
_sanitize_relative_archive_path = _support._sanitize_relative_archive_path
_resolve_safe_target_path = _support._resolve_safe_target_path
_extract_member_rel_path = _support._extract_member_rel_path
_now_utc_iso = _support._now_utc_iso
_sha256_bytes = _support._sha256_bytes
_json_bytes = _support._json_bytes
_iter_files_recursive = _support._iter_files_recursive
_dedupe_profile_ids = _support._dedupe_profile_ids
_shorten_text = _support._shorten_text
_display_value = _support._display_value
_diff_flat_maps = _support._diff_flat_maps
_flatten_mapping_for_diff = _support._flatten_mapping_for_diff
_flatten_replacements_for_diff = _support._flatten_replacements_for_diff
_blob_signature = _support._blob_signature
_collect_existing_text_files = _support._collect_existing_text_files
_collect_existing_text_signatures = _support._collect_existing_text_signatures
_build_manifest_files = _support._build_manifest_files
_bundle_paths_for_profile = _support._bundle_paths_for_profile
_save_settings_payload = _support._save_settings_payload
_save_replacements_payload = _support._save_replacements_payload
_load_json_from_bundle = _support._load_json_from_bundle
_merge_replacements = _support._merge_replacements
_iter_bundle_members = _support._iter_bundle_members
_import_texts_from_bundle = _support._import_texts_from_bundle


def _normalize_import_mode(mode: str) -> str:
    return _support._normalize_import_mode(mode)


def _normalize_import_scopes(include_scopes: Optional[Sequence[str]]) -> Tuple[str, ...]:
    return _support._normalize_import_scopes(
        include_scopes,
        default_scopes=IMPORT_SCOPES_DEFAULT,
    )


def _read_manifest(zf: zipfile.ZipFile) -> Dict[str, object]:
    return _support._read_manifest(
        zf,
        manifest_path=BUNDLE_MANIFEST_PATH,
        schema_version=BUNDLE_SCHEMA_VERSION,
    )


def _validate_manifest(manifest: Mapping[str, object]) -> List[Dict[str, object]]:
    return _support._validate_manifest(manifest)


def _load_bundle_profile_rows(zf: zipfile.ZipFile) -> List[Dict[str, object]]:
    return _support._load_bundle_profile_rows(
        zf,
        manifest_path=BUNDLE_MANIFEST_PATH,
        schema_version=BUNDLE_SCHEMA_VERSION,
    )


def _build_diff_rows_from_flat_maps(
    profile_id: str,
    scope: str,
    existing: Mapping[str, str],
    incoming: Mapping[str, str],
    mode: str,
) -> List[ImportDiffRow]:
    return _preview_runtime._build_diff_rows_from_flat_maps(
        profile_id=profile_id,
        scope=scope,
        existing=existing,
        incoming=incoming,
        mode=mode,
    )


def _build_profile_import_preview(
    zf: zipfile.ZipFile,
    app_dir: str,
    profile_row: Mapping[str, object],
    mode: str,
) -> Tuple[ProfileImportPreview, List[ImportDiffRow]]:
    return _preview_runtime._build_profile_import_preview(
        zf=zf,
        app_dir=app_dir,
        profile_row=profile_row,
        mode=mode,
    )

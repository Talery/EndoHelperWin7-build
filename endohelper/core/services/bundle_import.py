from __future__ import annotations

import logging
from typing import Optional, Sequence

from endohelper.core.services import bundle_common as _svc

LOGGER = logging.getLogger(__name__)

IMPORT_MODE_MERGE = _svc.IMPORT_MODE_MERGE
IMPORT_MODE_REPLACE = _svc.IMPORT_MODE_REPLACE
IMPORT_SCOPES_DEFAULT = _svc.IMPORT_SCOPES_DEFAULT
IMPORT_SCOPE_SETTINGS = _svc.IMPORT_SCOPE_SETTINGS
IMPORT_SCOPE_REPLACEMENTS = _svc.IMPORT_SCOPE_REPLACEMENTS
IMPORT_SCOPE_TEXTS = _svc.IMPORT_SCOPE_TEXTS
IMPORT_SCOPE_DOC_ASSETS = _svc.IMPORT_SCOPE_DOC_ASSETS
BundleImportResult = _svc.BundleImportResult
BundleImportPreview = _svc.BundleImportPreview
ImportDiffRow = _svc.ImportDiffRow
ProfileImportPreview = _svc.ProfileImportPreview


def preview_profiles_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = IMPORT_MODE_MERGE,
):
    result = _svc.preview_profiles_bundle(app_dir=app_dir, bundle_path=bundle_path, mode=mode)
    LOGGER.info(
        "[bundle.import] profile=%s mode=%s status=preview rows=%s",
        ",".join(result.profile_ids),
        mode,
        len(result.diff_rows),
    )
    return result


def preview_profile_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = IMPORT_MODE_MERGE,
):
    return preview_profiles_bundle(app_dir=app_dir, bundle_path=bundle_path, mode=mode)


def import_profiles_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = IMPORT_MODE_MERGE,
    include_scopes: Optional[Sequence[str]] = None,
):
    result = _svc.import_profiles_bundle(
        app_dir=app_dir,
        bundle_path=bundle_path,
        mode=mode,
        include_scopes=include_scopes,
    )
    LOGGER.info(
        "[bundle.import] profile=%s mode=%s status=ok files=%s",
        ",".join(result.profile_ids),
        result.mode,
        result.files_count,
    )
    return result


def import_profile_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = IMPORT_MODE_MERGE,
    include_scopes: Optional[Sequence[str]] = None,
):
    return import_profiles_bundle(
        app_dir=app_dir,
        bundle_path=bundle_path,
        mode=mode,
        include_scopes=include_scopes,
    )

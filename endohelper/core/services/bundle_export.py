from __future__ import annotations

import logging
from typing import Optional, Sequence

from endohelper.core.services import bundle_common as _svc

LOGGER = logging.getLogger(__name__)

BundleExportResult = _svc.BundleExportResult
PROFILE_BUNDLE_EXT = _svc.PROFILE_BUNDLE_EXT
ALL_PROFILES_BUNDLE_EXT = _svc.ALL_PROFILES_BUNDLE_EXT


def build_bundle_default_filename(profile_id: Optional[str] = None) -> str:
    value = _svc.build_bundle_default_filename(profile_id=profile_id)
    LOGGER.info("[bundle.export] profile=%s action=default_filename status=ok", profile_id or "all")
    return value


def export_profiles_bundle(
    app_dir: str,
    destination_path: str,
    profile_ids: Sequence[str],
    include_doc_templates: bool = False,
):
    result = _svc.export_profiles_bundle(
        app_dir=app_dir,
        destination_path=destination_path,
        profile_ids=profile_ids,
        include_doc_templates=include_doc_templates,
    )
    LOGGER.info(
        "[bundle.export] profile=%s mode=profiles status=ok files=%s",
        ",".join(result.profile_ids),
        result.files_count,
    )
    return result


def export_profile_bundle(
    app_dir: str,
    profile_id: str,
    destination_path: str,
    include_doc_templates: bool = False,
):
    result = _svc.export_profile_bundle(
        app_dir=app_dir,
        profile_id=profile_id,
        destination_path=destination_path,
        include_doc_templates=include_doc_templates,
    )
    LOGGER.info(
        "[bundle.export] profile=%s mode=single status=ok files=%s",
        profile_id,
        result.files_count,
    )
    return result


def export_all_profiles_bundle(
    app_dir: str,
    destination_path: str,
    include_doc_templates: bool = False,
):
    result = _svc.export_all_profiles_bundle(
        app_dir=app_dir,
        destination_path=destination_path,
        include_doc_templates=include_doc_templates,
    )
    LOGGER.info(
        "[bundle.export] profile=%s mode=all status=ok files=%s",
        ",".join(result.profile_ids),
        result.files_count,
    )
    return result

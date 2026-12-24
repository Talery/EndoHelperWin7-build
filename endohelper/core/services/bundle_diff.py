from __future__ import annotations

import logging
from typing import List

from endohelper.core.services import bundle_common as _svc

LOGGER = logging.getLogger(__name__)

ImportDiffRow = _svc.ImportDiffRow
BundleImportPreview = _svc.BundleImportPreview


def build_import_preview_lines(preview: BundleImportPreview) -> List[str]:
    lines = _svc.build_import_preview_lines(preview)
    LOGGER.info("[bundle.diff] profile=%s mode=%s status=ok lines=%s", ",".join(preview.profile_ids), preview.mode, len(lines))
    return lines

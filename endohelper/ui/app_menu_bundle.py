import os
from tkinter import filedialog, messagebox

from endohelper.config.replacements_store import load_replacements, save_replacements
from endohelper.core.services.menu_service import normalize_picked_path
from endohelper.core.services.bundle_export import (
    build_bundle_default_filename,
    export_all_profiles_bundle as export_all_profiles_bundle_data,
    export_profile_bundle as export_profile_bundle_data,
)
from endohelper.core.services.bundle_import import (
    IMPORT_MODE_MERGE,
    IMPORT_MODE_REPLACE,
    IMPORT_SCOPES_DEFAULT,
    import_profile_bundle as import_profile_bundle_data,
    preview_profile_bundle as preview_profile_bundle_data,
)
from endohelper.core.services.profile_service import DEFAULT_PROFILE_ID, normalize_profile_id
from endohelper.ui.app_utils import get_app_dir, normalize_path, open_folder
from endohelper.ui.app_menu_bundle_replacements import AppMenuBundleReplacementsMixin
from endohelper.ui.app_menu_bundle_transfer import AppMenuBundleTransferMixin
from endohelper.ui.windows import ImportPreviewWindow, ReplacementsWindow


class AppMenuBundleMixin(AppMenuBundleTransferMixin, AppMenuBundleReplacementsMixin):
    pass

import os
import re
import shutil
import tkinter as tk

from endohelper.features import is_enabled
from endohelper.config.profile_store import PROFILE_STATE_FILE, load_active_profile, save_active_profile
from endohelper.config.settings_store import load_settings
from endohelper.core.services.profile_service import (
    DEFAULT_SECTION_MODULE_FILES,
    DEFAULT_SECTION_TEMPLATE_FILES,
    DEFAULT_PROFILE_ID,
    GASTRO_TEXTS_DIR,
    ensure_profile_storage_paths,
    get_profile,
    iter_profiles,
    normalize_profile_id,
    resolve_section_module_files,
    resolve_section_template_files,
)
from endohelper.core.services.conclusion_order_service import sanitize_priority_map
from endohelper.core.services.hotkeys_service import normalize_hotkeys_map
from endohelper.ui.app_utils import ensure_protocol_texts_near_exe, get_app_dir, normalize_path
from endohelper.ui.app_state_init import AppStateInitMixin
from endohelper.ui.app_state_profile_meta import AppStateProfileMetaMixin
from endohelper.ui.app_state_runtime import AppStateRuntimeMixin
from endohelper.ui.app_state_storage import AppStateStorageMixin
from endohelper.schema import COLUMN_DEFAULTS

DEFAULT_TEXTS_DIR = GASTRO_TEXTS_DIR
_ALL_SECTIONS = ("esophagus", "stomach", "duodenum")


class AppStateMixin(
    AppStateInitMixin,
    AppStateRuntimeMixin,
    AppStateStorageMixin,
    AppStateProfileMetaMixin,
):
    pass


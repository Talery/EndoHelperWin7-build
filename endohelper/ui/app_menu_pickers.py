import os
import tkinter as tk
from tkinter import filedialog, ttk

from endohelper.core.services.menu_service import (
    build_column_mapping_dialog_data,
    normalize_picked_path,
    resolve_column_mapping_save,
    resolve_dialog_initial_dir,
)
from endohelper.core.services.profile_service import GASTRO_TEXTS_DIR
from endohelper.core.services.sheet_service import (
    build_sheet_selector_ui_state,
    load_sheet_selector_data,
    pick_initial_sheet_name,
    resolve_sheet_selection_save,
)
from endohelper.ui.app_utils import ensure_protocol_texts_near_exe, get_app_dir, normalize_path
from endohelper.ui.app_menu_pickers_basic import AppMenuPickersBasicMixin
from endohelper.ui.app_menu_pickers_selectors import AppMenuPickersSelectorsMixin

DEFAULT_TEXTS_DIR = GASTRO_TEXTS_DIR


class AppMenuPickersMixin(AppMenuPickersSelectorsMixin, AppMenuPickersBasicMixin):
    pass

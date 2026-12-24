import os
import tkinter as tk
from tkinter import Menu, filedialog, messagebox, ttk

from endohelper.features import is_enabled
from endohelper.config.settings_store import save_settings
from endohelper.core.errors import ValidationError
from endohelper.core.services.menu_service import (
    build_column_mapping_dialog_data,
    build_current_paths_log_lines,
    build_settings_payload,
    ensure_existing_dir,
    format_base_section_state_message,
    format_shorten_logs_state_message,
    normalize_picked_path,
    resolve_column_mapping_save,
    resolve_dialog_initial_dir,
)
from endohelper.core.services.hotkeys_service import (
    HOTKEY_ACTION_COLUMN_MAPPING,
    HOTKEY_ACTION_FOCUS_STUDY,
    HOTKEY_ACTION_GENERATE,
    HOTKEY_ACTION_OPEN_EDITOR,
    HOTKEY_ACTION_OPEN_HELP,
    HOTKEY_ACTION_OPEN_SETTINGS,
    HOTKEY_ACTION_PREVIEW,
    HOTKEY_ACTION_PRINT,
    HOTKEY_ACTION_SHEET_SELECTOR,
    normalize_hotkeys_map,
)
from endohelper.core.services.bundle_export import (
    build_bundle_default_filename,
    export_all_profiles_bundle as export_all_profiles_bundle_data,
    export_profile_bundle as export_profile_bundle_data,
)
from endohelper.core.services.bundle_import import (
    IMPORT_MODE_MERGE,
    IMPORT_MODE_REPLACE,
    import_profile_bundle as import_profile_bundle_data,
    preview_profile_bundle as preview_profile_bundle_data,
)
from endohelper.core.services.sheet_service import (
    build_sheet_selector_ui_state,
    load_sheet_selector_data,
    pick_initial_sheet_name,
    resolve_sheet_selection_save,
)
from endohelper.ui.app_menu_actions import AppMenuActionsMixin
from endohelper.ui.app_menu_base_sections import AppMenuBaseSectionsMixin
from endohelper.ui.app_menu_bundle import AppMenuBundleMixin
from endohelper.ui.app_menu_compat import AppMenuCompatMixin
from endohelper.ui.app_menu_hotkeys import AppMenuHotkeysMixin
from endohelper.ui.app_menu_pickers import AppMenuPickersMixin
from endohelper.ui.app_menu_section_helpers import (
    get_section_titles_for_menu,
    get_visible_sections_for_menu,
    section_label_for_menu,
)
from endohelper.ui.app_menu_settings import AppMenuSettingsMixin
from endohelper.ui.app_menu_settings_hub import AppMenuSettingsHubMixin
from endohelper.ui.app_utils import (
    ensure_protocol_texts_near_exe,
    get_app_dir,
    normalize_path,
    open_folder,
    open_path,
)
from endohelper.ui.help_window import show_help_manual_window
from endohelper.ui.online_updates import check_for_online_updates
from endohelper.ui.windows import ImportPreviewWindow, SettingsHubWindow


class AppMenuMixin(
    AppMenuActionsMixin,
    AppMenuBaseSectionsMixin,
    AppMenuCompatMixin,
    AppMenuHotkeysMixin,
    AppMenuSettingsHubMixin,
    AppMenuSettingsMixin,
    AppMenuBundleMixin,
    AppMenuPickersMixin,
):
    _settings_save_job = None
    _settings_save_failed = False
    _settings_saved_feedback_job = None
    _app_hotkey_bindings = None
    _BASE_SECTION_DEFAULT_TITLES = {
        "esophagus": "Пищевод",
        "stomach": "Желудок",
        "duodenum": "ДПК",
    }

    def _menu_owner(self):
        owner = getattr(self, "_app", None)
        if owner is not None:
            return owner
        return self

    # --------- MENU BUILD ---------
    def build_menu(self):
        # Build top application menu.
        menubar = Menu(self)

        settings_menu = Menu(menubar, tearoff=0)
        settings_menu.add_command(
            label="\u0426\u0435\u043d\u0442\u0440 \u043d\u0430\u0441\u0442\u0440\u043e\u0435\u043a\u2026",
            command=self.open_settings_hub,
        )
        settings_menu.add_separator()
        if is_enabled("protocol_editor"):
            settings_menu.add_command(
                label="\u0420\u0435\u0434\u0430\u043a\u0442\u043e\u0440 \u043f\u0440\u043e\u0442\u043e\u043a\u043e\u043b\u043e\u0432\u2026",
                command=self.open_protocol_editor,
            )
            settings_menu.add_separator()
        settings_menu.add_command(
            label="\u041f\u043e\u043a\u0430\u0437\u0430\u0442\u044c \u0442\u0435\u043a\u0443\u0449\u0438\u0435 \u043f\u0443\u0442\u0438 (\u0432 \u043b\u043e\u0433)",
            command=self.show_current_paths,
        )
        settings_menu.add_command(
            label="\u041e\u0442\u043a\u0440\u044b\u0442\u044c \u043f\u0430\u043f\u043a\u0443 \u0441\u043e\u0445\u0440\u0430\u043d\u0435\u043d\u0438\u044f \u043f\u043e \u0443\u043c\u043e\u043b\u0447\u0430\u043d\u0438\u044e",
            command=self.open_default_save_dir,
        )
        settings_menu.add_separator()

        settings_menu.add_checkbutton(
            label="\u0421\u043e\u043a\u0440\u0430\u0449\u0430\u0442\u044c \u0424\u0418\u041e \u0432 \u043b\u043e\u0433\u0430\u0445",
            variable=self.shorten_fio_in_log_var,
            command=self.on_toggle_shorten_logs,
        )
        if is_enabled("conclusion_dragdrop"):
            settings_menu.add_checkbutton(
                label="Drag-and-drop пунктов заключения",
                variable=self.conclusion_dragdrop_enabled_var,
                command=self.on_toggle_conclusion_dragdrop,
            )
        else:
            try:
                self.conclusion_dragdrop_enabled_var.set(False)
            except Exception:
                pass
        compact = getattr(self._menu_owner(), "_compact", None)
        if compact is None:
            base_menu = Menu(settings_menu, tearoff=0)
            self._base_menu = base_menu
            self._rebuild_base_section_menu()
            settings_menu.add_cascade(
                label='\u041f\u043e\u043a\u0430\u0437\u044b\u0432\u0430\u0442\u044c "\u0411\u0430\u0437\u0430" \u043f\u043e \u043e\u0442\u0434\u0435\u043b\u0430\u043c',
                menu=base_menu,
            )
        settings_menu.add_separator()
        settings_menu.add_command(
            label="\u041f\u043e\u043c\u043e\u0449\u044c\u2026",
            command=self.open_help_manual,
        )
        settings_menu.add_command(
            label="Проверить обновления…",
            command=lambda: check_for_online_updates(self._menu_owner()),
        )

        if compact is not None:
            compact.settings_menu = settings_menu
        else:
            menubar.add_cascade(label="Настройки", menu=settings_menu)
            self.config(menu=menubar)
        self._bind_app_hotkeys()



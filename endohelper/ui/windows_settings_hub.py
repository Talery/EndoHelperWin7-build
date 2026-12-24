import tkinter as tk
from tkinter import ttk
from typing import Callable, Dict, List, Optional

from endohelper.core.services.hotkeys_service import HOTKEY_ACTIONS, format_hotkey_for_ui
from endohelper.core.services.operation_table_sources_service import MAX_OPERATION_TABLE_SOURCES
from endohelper.ui.windows_settings_hub_logic import SettingsHubLogicMixin
from endohelper.ui.windows_settings_hub_normalize import SettingsHubNormalizeMixin
from endohelper.ui.windows_settings_hub_scroll import SettingsHubScrollMixin
from endohelper.ui.windows_settings_hub_view import SettingsHubViewMixin


class SettingsHubWindow(
    SettingsHubViewMixin,
    SettingsHubScrollMixin,
    SettingsHubLogicMixin,
    SettingsHubNormalizeMixin,
    tk.Toplevel,
):
    _EXCEL_EXTS = {".xlsx", ".xlsm", ".ods"}
    _TEMPLATE_EXTS = {".doc", ".docx", ".docm", ".dotx", ".dotm", ".odt"}

    def __init__(
        self,
        master,
        values: Optional[Dict[str, object]] = None,
        *,
        on_apply: Optional[Callable[[Dict[str, object]], None]] = None,
        get_values: Optional[Callable[[], Dict[str, object]]] = None,
        on_open_sheet_selector: Optional[Callable[[], None]] = None,
        on_open_column_mapping: Optional[Callable[[], None]] = None,
        on_export_active: Optional[Callable[[], None]] = None,
        on_export_all: Optional[Callable[[], None]] = None,
        on_import_bundle: Optional[Callable[[], None]] = None,
        open_folder_callback: Optional[Callable[[str], None]] = None,
        normalize_path_fn: Optional[Callable[[str], str]] = None,
        app_dir: str = "",
        profile_label: str = "",
        mode_kind: str = "",
    ):
        super().__init__(master)
        try:
            self.title("Настройки")
            self.geometry("960x620")
            self.minsize(820, 520)
            self.transient(master)
            self.protocol("WM_DELETE_WINDOW", self._on_close)

            self._on_apply = on_apply
            self._get_values = get_values
            self._on_open_sheet_selector = on_open_sheet_selector
            self._on_open_column_mapping = on_open_column_mapping
            self._on_export_active = on_export_active
            self._on_export_all = on_export_all
            self._on_import_bundle = on_import_bundle
            self._open_folder_callback = open_folder_callback
            self._normalize_path = normalize_path_fn or (lambda p: str(p or "").strip())
            self._app_dir = str(app_dir or "").strip()
            self._profile_label = str(profile_label or "").strip()
            self._mode_kind = str(mode_kind or "").strip().lower()

            normalized = self._normalize_values(values)
            self._initial_values = dict(normalized)
            self._trace_lock = False

            self.excel_path_var = tk.StringVar(value=normalized["excel_path"])
            self.sheet_name_var = tk.StringVar(value=normalized["sheet_name"])
            self.use_active_sheet_var = tk.BooleanVar(value=normalized["use_active_sheet"])
            self.template_path_var = tk.StringVar(value=normalized["template_path"])
            self.consent_template_path_var = tk.StringVar(value=normalized["consent_template_path"])
            self.texts_dir_var = tk.StringVar(value=normalized["texts_dir"])
            self.default_save_dir_var = tk.StringVar(value=normalized["default_save_dir"])
            self.conclusion_dragdrop_enabled_var = tk.BooleanVar(value=normalized["conclusion_dragdrop_enabled"])
            self._hotkey_vars = {
                action: tk.StringVar(value=format_hotkey_for_ui(normalized["hotkeys_map"].get(action, "")))
                for action in HOTKEY_ACTIONS
            }
            self._operation_table_sources = list(normalized.get("operation_table_sources", []) or [])
            self._operation_default_table_source_id = str(normalized.get("operation_default_table_source_id", "") or "")
            self._operation_source_index = None
            self._operation_source_sync_lock = False
            self.operation_source_id_var = tk.StringVar(value="")
            self.operation_source_title_var = tk.StringVar(value="")
            self.operation_source_excel_path_var = tk.StringVar(value="")
            self.operation_source_sheet_name_var = tk.StringVar(value="")
            self.operation_source_use_active_var = tk.BooleanVar(value=False)
            self.operation_source_excel_vars = [tk.StringVar(value="") for _ in range(MAX_OPERATION_TABLE_SOURCES)]
            self.operation_source_sheet_name_vars = [tk.StringVar(value="") for _ in range(MAX_OPERATION_TABLE_SOURCES)]
            self.operation_source_use_active_vars = [tk.BooleanVar(value=False) for _ in range(MAX_OPERATION_TABLE_SOURCES)]
            self.operation_source_sheet_summary_vars = [
                tk.StringVar(value="Лист не выбран") for _ in range(MAX_OPERATION_TABLE_SOURCES)
            ]
            self._sync_operation_source_slots_to_vars()

            self._status_labels: Dict[str, ttk.Label] = {}
            self._path_entries: Dict[str, ttk.Entry] = {}
            self._sheet_summary_var = tk.StringVar(value="")
            self._dirty_var = tk.StringVar(value="")
            self._search_var = tk.StringVar(value="")
            self._search_hint_var = tk.StringVar(value="Введите часть названия параметра и нажмите Enter.")
            self._search_targets: List[Dict[str, object]] = []
            self._notebook: Optional[ttk.Notebook] = None
            self._tab_data: Optional[ttk.Frame] = None
            self._tab_templates: Optional[ttk.Frame] = None
            self._tab_save: Optional[ttk.Frame] = None
            self._tab_hotkeys: Optional[ttk.Frame] = None
            self._tab_profiles: Optional[ttk.Frame] = None

            self._build_ui()
            self._bind_mousewheel_scrolling()
            self._bind_traces()
            self._bind_search()
            self._update_sheet_summary()
            self._validate_all()
            self._update_dirty_state()
            self._on_search_changed()
        except Exception:
            try:
                self.destroy()
            except Exception:
                pass
            raise

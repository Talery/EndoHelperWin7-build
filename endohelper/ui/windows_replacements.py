import tkinter as tk

from endohelper.config.replacements_store import load_replacements
from endohelper.ui.windows_replacements_actions import ReplacementsWindowActionsMixin
from endohelper.ui.windows_replacements_shortcuts import ReplacementsWindowShortcutsMixin
from endohelper.ui.windows_replacements_store import ReplacementsWindowStoreMixin
from endohelper.ui.windows_replacements_view import ReplacementsWindowViewMixin


class ReplacementsWindow(
    ReplacementsWindowViewMixin,
    ReplacementsWindowStoreMixin,
    ReplacementsWindowActionsMixin,
    ReplacementsWindowShortcutsMixin,
    tk.Toplevel,
):
    def __init__(self, master, log_ok, log_info, log_err, replacements_path: str = "", profile_label: str = ""):
        # Инициализировать окно редактирования замен.
        super().__init__(master)
        self.title("Настройки — Замены")
        self.geometry("780x540")
        self.minsize(660, 470)

        self.log_ok = log_ok
        self.log_info = log_info
        self.log_err = log_err

        self.replacements_path = (replacements_path or "").strip()
        self.profile_label = (profile_label or "").strip()
        self.device_map, self.doctor_map, self.nurse_map = load_replacements(self.replacements_path or None)

        self._build_ui()
        self._load_all_to_tables()


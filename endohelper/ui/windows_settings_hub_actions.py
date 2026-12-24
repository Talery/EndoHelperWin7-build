import tkinter as tk
from tkinter import messagebox
from typing import Callable, Optional

from endohelper.ui.placeholder_reference import show_placeholder_reference_window


class SettingsHubActionsMixin:
    def _run_external_action(self, callback: Optional[Callable[[], None]]) -> None:
        if not callable(callback):
            return
        if not self._apply():
            return
        had_modal_grab = False
        try:
            had_modal_grab = self.grab_current() == self
        except Exception:
            had_modal_grab = False
        if had_modal_grab:
            try:
                self.grab_release()
            except Exception:
                pass
        try:
            result = callback()
            if isinstance(result, tk.Toplevel):
                try:
                    if bool(result.winfo_exists()):
                        self.wait_window(result)
                except Exception:
                    pass
        finally:
            self._sync_from_host()
            if had_modal_grab and bool(self.winfo_exists()):
                try:
                    self.grab_set()
                except Exception:
                    pass
                try:
                    self.focus_set()
                except Exception:
                    pass

    def _open_sheet_selector_action(self) -> None:
        self._run_external_action(self._on_open_sheet_selector)

    def _open_column_mapping_action(self) -> None:
        self._run_external_action(self._on_open_column_mapping)

    def _run_export_active(self) -> None:
        self._run_external_action(self._on_export_active)

    def _run_export_all(self) -> None:
        self._run_external_action(self._on_export_all)

    def _run_import_bundle(self) -> None:
        self._run_external_action(self._on_import_bundle)

    def _show_placeholder_reference(self) -> None:
        show_placeholder_reference_window(self, profile_label=str(getattr(self, "_profile_label", "") or "").strip())

    def _on_apply_clicked(self) -> None:
        self._apply()

    def _on_ok(self) -> None:
        if self._apply():
            self.destroy()

    def _on_close(self) -> None:
        if self._is_dirty():
            answer = messagebox.askyesnocancel(
                "Настройки",
                "Сохранить изменения перед закрытием?",
                parent=self,
            )
            if answer is None:
                return
            if answer and not self._apply():
                return
        self.destroy()

    def show_modal(self) -> None:
        try:
            self.grab_set()
        except Exception:
            pass
        try:
            self.wait_visibility()
        except Exception:
            pass
        try:
            self.focus_set()
        except Exception:
            pass
        self.wait_window()

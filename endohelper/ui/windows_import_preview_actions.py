from tkinter import messagebox


class ImportPreviewActionsMixin:
    def _on_apply(self):
        if not self.selected_scopes():
            messagebox.showwarning("Импорт", "Выберите хотя бы одну область для импорта.", parent=self)
            return
        self._confirmed = True
        self.destroy()

    def _on_cancel(self):
        self._confirmed = False
        self.destroy()

    def show_modal(self) -> bool:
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
        return bool(self._confirmed)

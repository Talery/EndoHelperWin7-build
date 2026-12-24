import tkinter as tk
from tkinter import ttk


class AppUILogMixin:
    def _build_log_panel(self, root):
        # Logs panel.
        frm_status = ttk.LabelFrame(root, text="Лог")
        frm_status.pack(fill="x", pady=6)

        log_body = ttk.Frame(frm_status)
        log_body.pack(fill="x", padx=10, pady=8)

        self.status_txt = tk.Text(log_body, height=3, wrap="word")
        scr = ttk.Scrollbar(log_body, orient="vertical", command=self.status_txt.yview)
        self.status_txt.configure(yscrollcommand=scr.set)
        try:
            from endohelper.ui.app_utils import _bind_text_widget_shortcuts

            _bind_text_widget_shortcuts(self.status_txt)
        except Exception:
            pass
        self.status_txt.pack(side="left", fill="both", expand=True)
        scr.pack(side="right", fill="y")
        self.status_txt.configure(state="disabled")
        self.status_txt.tag_configure("ERR", foreground="red")
        self.status_txt.tag_configure("OK", foreground="green")
        self.status_txt.tag_configure("INFO", foreground="black")

        self._log_context_menu = tk.Menu(self, tearoff=0)
        self._log_context_menu.add_command(label="Копировать выделенное", command=self._copy_log_selection)
        self._log_context_menu.add_command(label="Копировать всё", command=self._copy_log_all)
        self.status_txt.bind("<Button-3>", self._show_log_context_menu, add="+")

    def _show_log_context_menu(self, event):
        menu = getattr(self, "_log_context_menu", None)
        if menu is None:
            return
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            try:
                menu.grab_release()
            except Exception:
                pass
        return "break"

    def _copy_to_clipboard(self, text: str) -> None:
        value = str(text or "")
        if not value:
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(value)
        except Exception:
            pass

    def _copy_log_selection(self) -> None:
        txt = getattr(self, "status_txt", None)
        if txt is None:
            return
        try:
            selected = txt.get("sel.first", "sel.last")
        except Exception:
            selected = ""
        self._copy_to_clipboard(selected)

    def _copy_log_all(self) -> None:
        get_text = getattr(self, "get_log_text", None)
        if not callable(get_text):
            return
        self._copy_to_clipboard(get_text())

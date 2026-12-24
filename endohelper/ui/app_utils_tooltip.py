import tkinter as tk


class ToolTip:
    def __init__(self, widget: tk.Misc, text: str, *, delay_ms: int = 450, wraplength: int = 360):
        self.widget = widget
        self.text = str(text or "").strip()
        self.delay_ms = max(120, int(delay_ms))
        self.wraplength = max(120, int(wraplength))
        self._after_id = None
        self._window = None
        self._bind_events()

    def _bind_events(self) -> None:
        try:
            self.widget.bind("<Enter>", self._on_enter, add="+")
            self.widget.bind("<Leave>", self._on_leave, add="+")
            self.widget.bind("<ButtonPress>", self._on_leave, add="+")
            self.widget.bind("<Destroy>", self._on_leave, add="+")
        except Exception:
            pass

    def _on_enter(self, _event=None) -> None:
        if not self.text:
            return
        self._cancel_scheduled_show()
        try:
            self._after_id = self.widget.after(self.delay_ms, self._show)
        except Exception:
            self._after_id = None

    def _on_leave(self, _event=None) -> None:
        self._cancel_scheduled_show()
        self._hide()

    def _cancel_scheduled_show(self) -> None:
        if not self._after_id:
            return
        try:
            self.widget.after_cancel(self._after_id)
        except Exception:
            pass
        self._after_id = None

    def _show(self) -> None:
        self._after_id = None
        if self._window is not None or not self.text:
            return
        try:
            x = self.widget.winfo_rootx() + 14
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 8
            tip = tk.Toplevel(self.widget)
            tip.wm_overrideredirect(True)
            try:
                tip.wm_attributes("-topmost", True)
            except Exception:
                pass
            tip.wm_geometry(f"+{int(x)}+{int(y)}")
            label = tk.Label(
                tip,
                text=self.text,
                justify="left",
                bg="#FFFFE1",
                fg="#222222",
                relief="solid",
                borderwidth=1,
                padx=6,
                pady=3,
                wraplength=self.wraplength,
                font=("Segoe UI", 9),
            )
            label.pack()
            self._window = tip
        except Exception:
            self._window = None

    def _hide(self) -> None:
        window = self._window
        self._window = None
        if window is None:
            return
        try:
            window.destroy()
        except Exception:
            pass

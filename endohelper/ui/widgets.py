import tkinter as tk
from tkinter import ttk


class ScrollableFrame(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)

        self.canvas = tk.Canvas(self, highlightthickness=0)
        self.vscroll = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self._on_canvas_yview)

        self.inner = ttk.Frame(self.canvas)
        self.inner_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        self._hint_top = self.canvas.create_text(0, 0, text="▲", fill="#8a8a8a", state="hidden")
        self._hint_bottom = self.canvas.create_text(0, 0, text="▼", fill="#8a8a8a", state="hidden")

        self.canvas.pack(side="left", fill="both", expand=True)
        self.vscroll.pack(side="right", fill="y")

        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        self._block_up_scroll_predicate = None
        self._mousewheel_bound = False
        self.canvas.bind("<Enter>", self._bind_mousewheel, add=True)
        self.inner.bind("<Enter>", self._bind_mousewheel, add=True)
        self.canvas.bind("<Leave>", self._unbind_mousewheel, add=True)
        self.inner.bind("<Leave>", self._unbind_mousewheel, add=True)
        self.bind("<Destroy>", self._on_destroy, add=True)

        self.after(80, self._refresh_scroll_hints)

    def set_block_up_scroll_predicate(self, predicate):
        self._block_up_scroll_predicate = predicate if callable(predicate) else None

    def _is_from_scroll_region(self, widget) -> bool:
        w = widget
        while w is not None:
            if w == self.canvas or w == self.inner:
                return True
            w = getattr(w, "master", None)
        return False

    def _on_inner_configure(self, _event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self._refresh_scroll_hints()

    def _on_canvas_configure(self, event):
        self.canvas.itemconfigure(self.inner_id, width=event.width)
        self._refresh_scroll_hints()

    def _on_canvas_yview(self, first, last):
        self.vscroll.set(first, last)
        self._refresh_scroll_hints(float(first), float(last))

    def _refresh_scroll_hints(self, first=None, last=None):
        try:
            top, bottom = self.canvas.yview()
        except Exception:
            top, bottom = 0.0, 1.0

        if first is not None:
            top = float(first)
        if last is not None:
            bottom = float(last)

        try:
            width = int(self.canvas.winfo_width())
            height = int(self.canvas.winfo_height())
        except Exception:
            return
        if width <= 2 or height <= 2:
            return

        x = max(8, width - 16)
        self.canvas.coords(self._hint_top, x, 10)
        self.canvas.coords(self._hint_bottom, x, max(12, height - 10))

        can_scroll = (bottom - top) < 0.9999
        show_top = can_scroll and top > 0.001
        show_bottom = can_scroll and bottom < 0.999
        self.canvas.itemconfigure(self._hint_top, state=("normal" if show_top else "hidden"))
        self.canvas.itemconfigure(self._hint_bottom, state=("normal" if show_bottom else "hidden"))

    def _bind_mousewheel(self, _event=None):
        if self._mousewheel_bound:
            return
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self._mousewheel_bound = True

    def _unbind_mousewheel(self, _event=None):
        if not self._mousewheel_bound:
            return
        self.canvas.unbind_all("<MouseWheel>")
        self._mousewheel_bound = False

    def _on_destroy(self, event):
        if getattr(event, "widget", None) is self:
            self._unbind_mousewheel()

    def _text_can_scroll_in_direction(self, widget: tk.Text, steps: int) -> bool:
        try:
            top, bottom = widget.yview()
            top = float(top)
            bottom = float(bottom)
        except Exception:
            return True

        can_scroll_any = (bottom - top) < 0.9999
        if not can_scroll_any:
            return False
        if steps > 0:
            return bottom < 0.999
        if steps < 0:
            return top > 0.001
        return True

    def _on_mousewheel(self, event):
        try:
            steps = int(-1 * (event.delta / 120))
        except Exception:
            return None

        widget = getattr(event, "widget", None)
        if isinstance(widget, tk.Text):
            if self._text_can_scroll_in_direction(widget, steps):
                # Let text widget consume wheel when it can scroll itself.
                return None
            # Fallback: text cannot scroll (short content or boundary), scroll outer canvas.

        if not self._is_from_scroll_region(widget):
            return None
        try:
            if steps < 0:
                guard = self._block_up_scroll_predicate
                if callable(guard):
                    try:
                        if bool(guard()):
                            top, _bottom = self.canvas.yview()
                            if float(top) <= 0.0:
                                return "break"
                    except Exception:
                        pass
            if steps:
                self.canvas.yview_scroll(steps, "units")
                self._refresh_scroll_hints()
            return "break"
        except Exception:
            return None


class CollapsibleSection(ttk.Frame):
    def __init__(self, master, title: str):
        super().__init__(master)
        self.title = title
        self._opened = tk.BooleanVar(value=False)

        self.btn = ttk.Button(self, text=f"▶ {title}", command=self.toggle)
        self.btn.pack(fill="x")

        self.body = ttk.Frame(self)

    def toggle(self):
        if self._opened.get():
            self.close()
        else:
            self.open()

    def open(self):
        self._opened.set(True)
        self.btn.config(text=f"▼ {self.title}")
        self.body.pack(fill="x", pady=(6, 8))

    def close(self):
        self._opened.set(False)
        self.btn.config(text=f"▶ {self.title}")
        self.body.pack_forget()

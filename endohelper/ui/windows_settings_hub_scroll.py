import tkinter as tk
from typing import Optional


class SettingsHubScrollMixin:
    def _bind_mousewheel_scrolling(self) -> None:
        # Bind on the toplevel so wheel events from child widgets are captured too.
        self.bind("<MouseWheel>", self._on_mousewheel, add="+")
        self.bind("<Button-4>", self._on_mousewheel, add="+")
        self.bind("<Button-5>", self._on_mousewheel, add="+")

    @staticmethod
    def _resolve_scroll_canvas(widget: Optional[tk.Widget]) -> Optional[tk.Canvas]:
        current = widget
        while current is not None:
            if isinstance(current, tk.Canvas) and getattr(current, "_settings_hub_scroll_canvas", False):
                return current
            current = getattr(current, "master", None)
        return None

    def _on_mousewheel(self, event) -> Optional[str]:
        canvas = self._resolve_scroll_canvas(getattr(event, "widget", None))
        if canvas is None:
            return None
        if not bool(getattr(canvas, "_settings_hub_can_scroll", False)):
            return None

        delta_units = 0
        num = getattr(event, "num", None)
        if num == 4:
            delta_units = -1
        elif num == 5:
            delta_units = 1
        else:
            delta = int(getattr(event, "delta", 0) or 0)
            if delta == 0:
                return None
            if abs(delta) >= 120:
                delta_units = int(-delta / 120)
            else:
                delta_units = -1 if delta > 0 else 1

        if delta_units != 0:
            canvas.yview_scroll(delta_units, "units")
            return "break"
        return None

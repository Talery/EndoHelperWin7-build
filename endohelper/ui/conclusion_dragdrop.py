from __future__ import annotations

from typing import Optional, Tuple

from endohelper.core.services.conclusion_order_service import split_conclusion_items
from endohelper.ui.conclusion_dragdrop_events import ConclusionDragDropEventsMixin
from endohelper.ui.conclusion_dragdrop_visual import ConclusionDragDropVisualMixin


class ConclusionDragDropMixin(ConclusionDragDropEventsMixin, ConclusionDragDropVisualMixin):
    _CONCLUSION_DRAG_HOVER_TAG = "ConclusionDragHover"
    _CONCLUSION_DRAG_ACTIVE_TAG = "ConclusionDragActive"
    _conclusion_drag_ctx = None
    _conclusion_drop_indicator = None
    _conclusion_drop_indicator_pos: Optional[Tuple[int, int]] = None
    _conclusion_painted_key: Optional[Tuple[str, int, int, int]] = None

    def _is_conclusion_dragdrop_enabled(self) -> bool:
        is_operation_mode = getattr(self, "_is_operation_mode", None)
        if callable(is_operation_mode):
            try:
                if bool(is_operation_mode()):
                    return False
            except Exception:
                pass
        var = getattr(self, "conclusion_dragdrop_enabled_var", None)
        if var is None:
            return True
        try:
            return bool(var.get())
        except Exception:
            return bool(var)

    def bind_conclusion_dragdrop(self) -> None:
        txt = self.txt_conclusion
        if not txt:
            return
        try:
            if bool(getattr(txt, "_conclusion_dragdrop_bound", False)):
                return
        except Exception:
            pass
        try:
            try:
                default_cursor = str(txt.cget("cursor") or "").strip()
            except Exception:
                default_cursor = ""
            setattr(txt, "_conclusion_default_cursor", default_cursor or "xterm")
            setattr(txt, "_conclusion_cursor_applied", default_cursor or "xterm")
            txt.tag_configure(self._CONCLUSION_DRAG_HOVER_TAG, background="#FFF3C4", foreground="#111111")
            txt.tag_configure(self._CONCLUSION_DRAG_ACTIVE_TAG, background="#FFE08A", foreground="#111111")
            txt.bind("<ButtonPress-1>", self._on_conclusion_mouse_down, add="+")
            txt.bind("<B1-Motion>", self._on_conclusion_mouse_drag, add="+")
            txt.bind("<ButtonRelease-1>", self._on_conclusion_mouse_up, add="+")
            txt.bind("<Motion>", self._on_conclusion_mouse_move, add="+")
            txt.bind("<Escape>", self._cancel_conclusion_drag, add="+")
            txt.bind("<FocusOut>", self._cancel_conclusion_drag, add="+")
            txt.bind("<Unmap>", self._cancel_conclusion_drag, add="+")
            txt.bind("<Leave>", self._on_conclusion_mouse_leave, add="+")
            txt.bind("<KeyRelease>", lambda _e: self._refresh_conclusion_drag_hint(), add="+")
            setattr(txt, "_conclusion_dragdrop_bound", True)
        except Exception:
            pass
        var = getattr(self, "conclusion_dragdrop_enabled_var", None)
        if var is not None and hasattr(var, "trace_add") and not getattr(self, "_conclusion_dragdrop_trace_id", None):
            try:
                self._conclusion_dragdrop_trace_id = var.trace_add(
                    "write",
                    lambda *_args: self._on_conclusion_dragdrop_setting_changed(),
                )
            except Exception:
                self._conclusion_dragdrop_trace_id = None
        self._refresh_conclusion_drag_hint()

    def _set_conclusion_drag_hint(self, message: str) -> None:
        var = getattr(self, "conclusion_dragdrop_hint_var", None)
        if var is None or not hasattr(var, "set"):
            return
        try:
            target = str(message or "").strip()
            current = ""
            if hasattr(var, "get"):
                try:
                    current = str(var.get() or "").strip()
                except Exception:
                    current = ""
            if current == target:
                return
            var.set(target)
        except Exception:
            pass

    def _refresh_conclusion_drag_hint(self) -> None:
        txt = self.txt_conclusion
        if not txt:
            return
        if not self._is_conclusion_dragdrop_enabled():
            self._set_conclusion_drag_hint("Перетаскивание пунктов выключено в настройках.")
            return
        items = split_conclusion_items(self._get_text(txt))
        if len(items) < 2:
            self._set_conclusion_drag_hint("Добавьте минимум 2 пункта (через точку), чтобы их перетаскивать.")
            return
        self._set_conclusion_drag_hint("Тяните пункт на нужное место. Esc — отмена. Shift — выделение.")

    @staticmethod
    def _drag_label(text: str, max_len: int = 56) -> str:
        from endohelper.ui.conclusion_dragdrop_math import drag_label

        return drag_label(text=text, max_len=max_len)

    def _on_conclusion_dragdrop_setting_changed(self) -> None:
        self._clear_conclusion_drag_visuals()
        self._clear_conclusion_drag_context()
        self._refresh_conclusion_drag_hint()

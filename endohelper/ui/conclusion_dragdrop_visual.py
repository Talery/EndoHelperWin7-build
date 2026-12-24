from __future__ import annotations

import tkinter as tk
from typing import List, Optional, Tuple


class ConclusionDragDropVisualMixin:
    _CONCLUSION_DRAG_HOVER_TAG = "ConclusionDragHover"
    _CONCLUSION_DRAG_ACTIVE_TAG = "ConclusionDragActive"
    _conclusion_drop_indicator = None
    _conclusion_drop_indicator_pos: Optional[Tuple[int, int]] = None
    _conclusion_painted_key: Optional[Tuple[str, int, int, int]] = None

    def _conclusion_index_from_offset(self, offset: int) -> str:
        try:
            return self.txt_conclusion.index(f"1.0 + {max(0, int(offset))} chars")
        except Exception:
            return "1.0"

    def _clear_conclusion_drag_visuals(self) -> None:
        txt = self.txt_conclusion
        if not txt:
            return
        try:
            txt.tag_remove(self._CONCLUSION_DRAG_HOVER_TAG, "1.0", "end")
            txt.tag_remove(self._CONCLUSION_DRAG_ACTIVE_TAG, "1.0", "end")
        except Exception:
            pass
        self._conclusion_painted_key = None
        self._hide_conclusion_drop_indicator()
        self._set_conclusion_drag_cursor(None)

    def _set_conclusion_drag_cursor(self, cursor: Optional[str]) -> None:
        txt = self.txt_conclusion
        if not txt:
            return
        try:
            default_cursor = getattr(txt, "_conclusion_default_cursor", "xterm")
            target_cursor = cursor or default_cursor
            current_cursor = getattr(txt, "_conclusion_cursor_applied", None)
            if current_cursor == target_cursor:
                return
            txt.configure(cursor=target_cursor)
            setattr(txt, "_conclusion_cursor_applied", target_cursor)
        except Exception:
            pass

    def _ensure_conclusion_drop_indicator(self):
        txt = self.txt_conclusion
        if not txt:
            return None
        indicator = getattr(self, "_conclusion_drop_indicator", None)
        if indicator is not None:
            return indicator
        try:
            indicator = tk.Frame(txt, bg="#087d75", bd=0, highlightthickness=0, cursor="fleur")
            self._conclusion_drop_indicator = indicator
            return indicator
        except Exception:
            return None

    def _hide_conclusion_drop_indicator(self) -> None:
        indicator = getattr(self, "_conclusion_drop_indicator", None)
        self._conclusion_drop_indicator_pos = None
        if indicator is None:
            return
        try:
            indicator.place_forget()
        except Exception:
            pass

    def _show_conclusion_drop_indicator(self, spans: List[Tuple[int, int, str]], insert_idx: int) -> None:
        txt = self.txt_conclusion
        if not txt or not spans:
            self._hide_conclusion_drop_indicator()
            return
        indicator = self._ensure_conclusion_drop_indicator()
        if indicator is None:
            return

        source = self._conclusion_drag_ctx["source"]
        after = insert_idx > source
        start, end, _ = spans[insert_idx - 1 if after else insert_idx]
        raw = self._conclusion_drag_ctx["raw"][start:end]
        offset = start + (len(raw.rstrip()) - 1 if after else len(raw) - len(raw.lstrip()))
        box = txt.bbox(self._conclusion_index_from_offset(offset))
        if not box:
            self._hide_conclusion_drop_indicator()
            return
        x, y, width, height = box
        x = max(0, min(txt.winfo_width() - 3, x + (width if after else 0) - 1))
        if self._conclusion_drop_indicator_pos != (x, y):
            indicator.place(x=x, y=y, width=3, height=height)
            indicator.lift()
            self._conclusion_drop_indicator_pos = (x, y)

    def _paint_conclusion_item(
        self,
        spans: List[Tuple[int, int, str]],
        item_index: Optional[int],
        *,
        active: bool = False,
    ) -> None:
        txt = self.txt_conclusion
        if not txt:
            return
        if item_index is not None and 0 <= item_index < len(spans):
            start, end, _item = spans[item_index]
            key = (
                "active" if active else "hover",
                int(start),
                int(end),
                int(len(spans)),
            )
            if self._conclusion_painted_key == key:
                return
        else:
            key = None
        try:
            txt.tag_remove(self._CONCLUSION_DRAG_HOVER_TAG, "1.0", "end")
            txt.tag_remove(self._CONCLUSION_DRAG_ACTIVE_TAG, "1.0", "end")
        except Exception:
            pass
        if item_index is None:
            self._conclusion_painted_key = None
            return
        if item_index < 0 or item_index >= len(spans):
            self._conclusion_painted_key = None
            return
        start, end, _item = spans[item_index]
        tag = self._CONCLUSION_DRAG_ACTIVE_TAG if active else self._CONCLUSION_DRAG_HOVER_TAG
        try:
            txt.tag_add(tag, self._conclusion_index_from_offset(start), self._conclusion_index_from_offset(end))
            self._conclusion_painted_key = key
        except Exception:
            pass

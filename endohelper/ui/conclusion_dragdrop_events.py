from __future__ import annotations

from endohelper.core.services.conclusion_order_service import (
    build_priority_map_from_order,
    reorder_conclusion_text,
    split_conclusion_items_with_spans,
)
from endohelper.ui.conclusion_dragdrop_offsets import ConclusionDragDropOffsetsMixin


class ConclusionDragDropEventsMixin(ConclusionDragDropOffsetsMixin):
    def _conclusion_hit(self, event, raw, spans):
        """Tk возвращает ближайший символ даже на пустом месте под текстом."""
        txt = self.txt_conclusion
        offset = self._conclusion_offset_from_event(event)
        if not spans or not 0 <= offset < len(raw) or raw[offset] in "\r\n":
            return None
        box = txt.bbox(self._conclusion_index_from_offset(offset))
        if not box:
            return None
        x, y, width, height = box
        if not (x <= event.x < x + width and y <= event.y < y + height):
            return None
        idx = self._conclusion_item_index_for_offset(spans, offset)
        start, end, _ = spans[idx]
        if not start <= offset < end or not raw[start:offset + 1].strip():
            return None
        return idx

    def _on_conclusion_mouse_move(self, event):
        txt = self.txt_conclusion
        if not txt or event.widget is not txt or self._conclusion_drag_ctx:
            return None
        if self._is_conclusion_dragdrop_enabled():
            raw = txt.get("1.0", "end-1c")
            spans = split_conclusion_items_with_spans(raw)
            if len(spans) >= 2:
                idx = self._conclusion_hit(event, raw, spans)
                if idx is not None:
                    self._paint_conclusion_item(spans, idx)
                    self._set_conclusion_drag_cursor("hand2")
                    return None
        if self._conclusion_painted_key is not None:
            self._clear_conclusion_drag_visuals()
        return None

    def _on_conclusion_mouse_leave(self, _event):
        if self._conclusion_drag_ctx:
            # Не запускать одновременно автопрокрутку выделения Tk.
            return "break"
        self._clear_conclusion_drag_visuals()
        return None

    def _cancel_conclusion_drag(self, _event=None):
        if self._conclusion_drag_ctx:
            self._clear_conclusion_drag_context()
            self._clear_conclusion_drag_visuals()
            return "break"
        return None

    def _on_conclusion_mouse_down(self, event):
        self._cancel_conclusion_drag()
        txt = self.txt_conclusion
        if (not txt or event.widget is not txt or not self._is_conclusion_dragdrop_enabled()
                or event.state & 0x0001):  # Shift сохраняет штатное выделение текста.
            return None
        raw = txt.get("1.0", "end-1c")
        spans = split_conclusion_items_with_spans(raw)
        if len(spans) < 2:
            return None
        source = self._conclusion_hit(event, raw, spans)
        if source is not None:
            self._conclusion_drag_ctx = {
                "source": source, "raw": raw, "spans": spans, "active": False,
                "x": event.x_root, "y": event.y_root,
            }
        # Обычный щелчок по-прежнему ставит курсор средствами Tk.
        return None

    def _conclusion_drop_target(self, event, ctx):
        txt = self.txt_conclusion
        if (event.widget is not txt or not 0 <= event.x < txt.winfo_width()
                or not 0 <= event.y < txt.winfo_height()
                or not self._is_conclusion_dragdrop_enabled()
                or txt.get("1.0", "end-1c") != ctx["raw"]):
            return None
        return self._conclusion_item_index_for_offset(
            ctx["spans"], self._conclusion_offset_from_event(event))

    def _on_conclusion_mouse_drag(self, event):
        ctx = self._conclusion_drag_ctx
        if not ctx:
            return None
        txt = self.txt_conclusion
        if not ctx["active"]:
            if max(abs(event.x_root - ctx["x"]), abs(event.y_root - ctx["y"])) < 6:
                return "break"
            ctx["active"] = True
            txt.tag_remove("sel", "1.0", "end")
            self._set_conclusion_drag_cursor("fleur")
            self._paint_conclusion_item(ctx["spans"], ctx["source"], active=True)
        self._preview_conclusion_drop(event, ctx)
        return "break"

    def _preview_conclusion_drop(self, event, ctx):
        txt = self.txt_conclusion
        job = ctx.pop("scroll_job", None)
        if job is not None:
            txt.after_cancel(job)
        target = self._conclusion_drop_target(event, ctx)
        if target is None or target == ctx["source"]:
            self._hide_conclusion_drop_indicator()
        else:
            self._show_conclusion_drop_indicator(ctx["spans"], target + int(target > ctx["source"]))
        if target is None:
            return
        top, bottom = txt.yview()
        step = 0
        if event.y < 9 and top > 0:
            step = -1
        elif event.y >= txt.winfo_height() - 9 and bottom < 1:
            step = 1
        if step:
            def scroll():
                ctx.pop("scroll_job", None)
                if self._conclusion_drag_ctx is ctx:
                    txt.yview_scroll(step, "units")
                    self._preview_conclusion_drop(event, ctx)

            ctx["scroll_job"] = txt.after(150, scroll)

    def _on_conclusion_mouse_up(self, event):
        ctx = self._conclusion_drag_ctx
        if not ctx:
            return None
        self._cancel_conclusion_drag()
        if not ctx["active"]:
            return None
        target = self._conclusion_drop_target(event, ctx)
        source = ctx["source"]
        if target is None or source == target:
            return "break"
        spans = ctx["spans"]
        new_text = reorder_conclusion_text(ctx["raw"], spans, source, target)
        if new_text == ctx["raw"]:
            return "break"
        txt = self.txt_conclusion
        txt.edit_separator()
        txt.replace("1.0", "end-1c", new_text)
        txt.edit_separator()
        ordered = split_conclusion_items_with_spans(new_text)
        self.conclusion_item_priority = build_priority_map_from_order([s[2] for s in ordered])
        self._save_settings_prefer_debounced()
        self._refresh_conclusion_drag_hint()
        if target < len(ordered):
            start = self._conclusion_index_from_offset(ordered[target][0])
            txt.mark_set("insert", start)
            txt.see(start)
        return "break"

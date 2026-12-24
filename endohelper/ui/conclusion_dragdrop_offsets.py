from __future__ import annotations

from typing import List, Optional, Tuple


class ConclusionDragDropOffsetsMixin:
    def _conclusion_offset_from_event(self, event) -> int:
        txt = self.txt_conclusion
        if not txt:
            return 0
        try:
            index = txt.index(f"@{event.x},{event.y}")
        except Exception:
            index = "1.0"
        try:
            count = txt.count("1.0", index, "chars")
            if count:
                return max(0, int(count[0]))
        except Exception:
            pass

        raw = self._get_text(txt)
        parts = str(index).split(".")
        if len(parts) != 2:
            return 0
        try:
            line_no = max(1, int(parts[0]))
            col_no = max(0, int(parts[1]))
        except Exception:
            return 0
        lines = raw.splitlines(True)
        if line_no <= 1:
            return min(col_no, len(raw))
        total = 0
        for idx, line in enumerate(lines, start=1):
            if idx >= line_no:
                break
            total += len(line)
        return min(total + col_no, len(raw))

    @staticmethod
    def _conclusion_item_index_for_offset(spans: List[Tuple[int, int, str]], offset: int) -> Optional[int]:
        from endohelper.ui.conclusion_dragdrop_math import item_index_for_offset

        return item_index_for_offset(spans=spans, offset=offset)

    @staticmethod
    def _conclusion_insert_index_for_offset(spans: List[Tuple[int, int, str]], offset: int) -> int:
        from endohelper.ui.conclusion_dragdrop_math import insert_index_for_offset

        return insert_index_for_offset(spans=spans, offset=offset)

    def _clear_conclusion_drag_context(self) -> None:
        job = (self._conclusion_drag_ctx or {}).pop("scroll_job", None)
        if job is not None:
            self.txt_conclusion.after_cancel(job)
        self._conclusion_drag_ctx = None

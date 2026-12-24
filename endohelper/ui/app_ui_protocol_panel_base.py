import tkinter as tk
from tkinter import ttk


class AppUIProtocolPanelBaseMixin:
    def _is_operation_mode_active_for_conclusion(self) -> bool:
        get_mode_kind = getattr(self, "_get_mode_kind", None)
        if not callable(get_mode_kind):
            return False
        try:
            return str(get_mode_kind() or "").strip().lower() == "operation"
        except Exception:
            return False

    def _on_conclusion_text_edited(self, _event=None) -> None:
        if getattr(_event, "keysym", "") == "Escape":
            return
        if self._is_operation_mode_active_for_conclusion():
            self.on_text_edited(section="stomach")
            return
        self.on_text_edited(is_conclusion=True)

    def _create_scrolled_text(self, parent, *, height: int) -> tk.Text:
        wrapper = ttk.Frame(parent)
        wrapper.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        txt = tk.Text(wrapper, height=height, wrap="word", undo=True)
        scr = ttk.Scrollbar(wrapper, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=scr.set)
        try:
            from endohelper.ui.app_utils import _bind_text_widget_shortcuts

            _bind_text_widget_shortcuts(txt)
        except Exception:
            pass

        txt.pack(side="left", fill="both", expand=True)
        scr.pack(side="right", fill="y")
        return txt

    def collapse_protocol_sections(self):
        # Collapse all sections.
        for section in (self.sec_esophagus, self.sec_stomach, self.sec_duodenum, self.sec_conclusion):
            try:
                section.close()
            except Exception:
                pass
        self._normalize_protocol_scroll_after_toggle()
        try:
            self.log_info("[FIX] Секции протокола свернуты, скролл возвращен к началу.")
        except Exception:
            pass

    def expand_protocol_sections(self):
        # Expand all sections.
        for section in (self.sec_esophagus, self.sec_stomach, self.sec_duodenum, self.sec_conclusion):
            try:
                section.open()
            except Exception:
                pass

    def _normalize_protocol_scroll_after_toggle(self):
        # Avoid stale scroll offset after drastic content-height changes.
        scroll = getattr(self, "scroll", None)
        if scroll is None:
            return
        canvas = getattr(scroll, "canvas", None)
        if canvas is not None and hasattr(canvas, "yview_moveto"):
            try:
                self.update_idletasks()
            except Exception:
                pass
            try:
                canvas.yview_moveto(0.0)
            except Exception:
                pass
        refresh_hints = getattr(scroll, "_refresh_scroll_hints", None)
        if callable(refresh_hints):
            try:
                refresh_hints()
            except Exception:
                pass

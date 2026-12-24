import tkinter as tk
from tkinter import ttk
from typing import Callable, Dict, List, Optional


class SettingsHubSearchMixin:
    def _bind_search(self) -> None:
        self._search_var.trace_add("write", lambda *_: self._on_search_changed())

    @staticmethod
    def _normalize_search_text(value: str) -> str:
        return " ".join(str(value or "").strip().lower().split())

    def _register_search_target(
        self,
        *,
        tab: Optional[ttk.Frame],
        keywords,
        focus_callback: Optional[Callable[[], None]] = None,
    ) -> None:
        text = " ".join(str(part or "") for part in (keywords or ()))
        normalized = self._normalize_search_text(text)
        if not normalized:
            return
        self._search_targets.append(
            {
                "tab": tab,
                "keywords": normalized,
                "focus": focus_callback,
            }
        )

    def _search_matches(self, query: str) -> List[Dict[str, object]]:
        normalized = self._normalize_search_text(query)
        if not normalized:
            return []
        tokens = [token for token in normalized.split(" ") if token]
        result: List[Dict[str, object]] = []
        for item in self._search_targets:
            text = self._normalize_search_text(item.get("keywords", ""))
            if tokens and all(token in text for token in tokens):
                result.append(item)
        return result

    @staticmethod
    def _focus_widget(widget: tk.Widget) -> None:
        try:
            widget.focus_set()
        except Exception:
            pass

    def _focus_path_entry(self, key: str) -> None:
        widget = self._path_entries.get(key)
        if widget is not None:
            self._focus_widget(widget)

    def _focus_first_search_match(self) -> None:
        matches = self._search_matches(self._search_var.get())
        if not matches:
            return
        first = matches[0]
        tab = first.get("tab")
        if self._notebook is not None and tab is not None:
            try:
                self._notebook.select(tab)
            except Exception:
                pass
        focus_callback = first.get("focus")
        if callable(focus_callback):
            try:
                self.after(0, focus_callback)
            except Exception:
                pass

    def _on_search_changed(self) -> None:
        query = self._search_var.get()
        if not self._normalize_search_text(query):
            self._search_hint_var.set("\u0412\u0432\u0435\u0434\u0438\u0442\u0435 \u0447\u0430\u0441\u0442\u044c \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044f \u043f\u0430\u0440\u0430\u043c\u0435\u0442\u0440\u0430 \u0438 \u043d\u0430\u0436\u043c\u0438\u0442\u0435 Enter.")
            return
        matches = self._search_matches(query)
        if not matches:
            self._search_hint_var.set("\u0421\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0439 \u043d\u0435 \u043d\u0430\u0439\u0434\u0435\u043d\u043e.")
            return
        self._search_hint_var.set(f"\u041d\u0430\u0439\u0434\u0435\u043d\u043e: {len(matches)}. Enter: \u043f\u0435\u0440\u0435\u0439\u0442\u0438 \u043a \u043f\u0435\u0440\u0432\u043e\u043c\u0443 \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u044e.")
        first = matches[0]
        tab = first.get("tab")
        if self._notebook is not None and tab is not None:
            try:
                self._notebook.select(tab)
            except Exception:
                pass

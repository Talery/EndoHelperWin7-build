import tkinter as tk
from tkinter import ttk
from typing import Callable

from endohelper.ui.windows_settings_hub_view_tabs import SettingsHubViewTabsMixin


class SettingsHubViewMixin(SettingsHubViewTabsMixin):
    def _build_ui(self) -> None:
        self._compact_dialog = bool(getattr(self.master, "_compact", None))
        if self._compact_dialog:
            from endohelper.ui.compact_dialogs import settings

            return settings(self)
        top = ttk.Frame(self)
        top.pack(fill="x", padx=12, pady=(10, 6))

        ttk.Label(
            top,
            text="Единое окно настройки путей, шаблонов и импорта/экспорта профилей.",
            foreground="#333",
        ).pack(anchor="w")
        if self._profile_label:
            ttk.Label(top, text=f"Активный профиль: {self._profile_label}", foreground="#555").pack(
                anchor="w", pady=(2, 0)
            )

        search_row = ttk.Frame(top)
        search_row.pack(fill="x", pady=(8, 0))
        ttk.Label(search_row, text="Поиск:").pack(side="left")
        search_entry = ttk.Entry(search_row, textvariable=self._search_var)
        search_entry.pack(side="left", fill="x", expand=True, padx=(6, 8))
        search_entry.bind("<Return>", lambda *_: self._focus_first_search_match())
        ttk.Button(search_row, text="Очистить", command=lambda: self._search_var.set("")).pack(side="left")
        ttk.Label(top, textvariable=self._search_hint_var, foreground="#666").pack(anchor="w", pady=(4, 0))

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=12, pady=6)
        self._notebook = notebook

        tab_main = ttk.Frame(notebook)
        tab_hotkeys = ttk.Frame(notebook)
        tab_profiles = ttk.Frame(notebook)
        self._tab_data = tab_main
        self._tab_templates = tab_main
        self._tab_save = tab_main
        self._tab_hotkeys = tab_hotkeys
        self._tab_profiles = tab_profiles

        notebook.add(tab_main, text="Основные")
        notebook.add(tab_hotkeys, text="Горячие клавиши")
        notebook.add(tab_profiles, text="Профили/Импорт")

        main_body = self._build_scrollable_tab_body(tab_main)
        hotkeys_body = self._build_scrollable_tab_body(tab_hotkeys)
        profiles_body = self._build_scrollable_tab_body(tab_profiles)

        self._build_data_tab(main_body)
        self._build_templates_tab(main_body)
        self._build_save_tab(main_body)
        self._build_hotkeys_tab(hotkeys_body)
        self._build_profiles_tab(profiles_body)

        footer = ttk.Frame(self)
        footer.pack(fill="x", padx=12, pady=(0, 12))

        ttk.Label(footer, textvariable=self._dirty_var, foreground="#555").pack(side="left")
        ttk.Button(footer, text="Проверить всё", command=self._validate_all).pack(side="right")
        ttk.Button(footer, text="ОК", command=self._on_ok).pack(side="right", padx=(0, 8))
        ttk.Button(footer, text="Применить", command=self._on_apply_clicked).pack(side="right", padx=(0, 8))
        ttk.Button(footer, text="Отмена", command=self._on_close).pack(side="right", padx=(0, 8))

    def _build_scrollable_tab_body(self, parent: ttk.Frame) -> ttk.Frame:
        container = ttk.Frame(parent)
        container.pack(fill="both", expand=True)

        canvas = tk.Canvas(container, borderwidth=0, highlightthickness=0)
        canvas._settings_hub_scroll_canvas = True  # type: ignore[attr-defined]
        canvas._settings_hub_can_scroll = False  # type: ignore[attr-defined]
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar_visible = True
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        body = ttk.Frame(canvas)
        window_id = canvas.create_window((0, 0), window=body, anchor="nw")

        def _set_scrollbar_visible(visible: bool) -> None:
            nonlocal scrollbar_visible
            if visible and not scrollbar_visible:
                scrollbar.pack(side="right", fill="y")
                scrollbar_visible = True
            elif not visible and scrollbar_visible:
                scrollbar.pack_forget()
                scrollbar_visible = False

        def _refresh_scroll_state(_event=None) -> None:
            viewport_height = max(int(canvas.winfo_height() or 0), 1)
            content_height = max(int(body.winfo_reqheight() or 0), 0)
            can_scroll = content_height > (viewport_height + 2)
            canvas._settings_hub_can_scroll = can_scroll  # type: ignore[attr-defined]
            _set_scrollbar_visible(can_scroll)
            if not can_scroll:
                try:
                    canvas.yview_moveto(0.0)
                except Exception:
                    pass

        def _sync_scroll_region(_event=None):
            bbox = canvas.bbox("all")
            if bbox is None:
                canvas.configure(scrollregion=(0, 0, 0, 0))
            else:
                canvas.configure(scrollregion=bbox)
            _refresh_scroll_state()

        def _sync_body_width(event):
            try:
                canvas.itemconfigure(window_id, width=event.width)
            except Exception:
                pass
            _refresh_scroll_state()

        body.bind("<Configure>", _sync_scroll_region)
        canvas.bind("<Configure>", _sync_body_width)
        self.after_idle(_refresh_scroll_state)

        return body

    def _build_path_row(
        self,
        parent: ttk.Frame,
        *,
        key: str,
        title: str,
        variable: tk.StringVar,
        pick_command: Callable[[], None],
        open_command: Callable[[], None],
        reset_command: Callable[[], None],
        tab: ttk.Frame,
        search_terms: tuple,
    ) -> None:
        if getattr(self, "_compact_dialog", False):
            from endohelper.ui.compact_dialogs import path_row

            return path_row(self, parent, key, title, variable, pick_command, open_command,
                            reset_command, tab, search_terms)
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=4)

        ttk.Label(row, text=title, width=30).pack(side="left")
        entry = ttk.Entry(row, textvariable=variable)
        entry.configure(state="readonly")
        entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._path_entries[key] = entry

        status = ttk.Label(row, text="не задано", width=10, anchor="center")
        status.pack(side="left")
        self._status_labels[key] = status

        ttk.Button(row, text="Изменить...", command=pick_command).pack(side="left", padx=(8, 0))
        ttk.Button(row, text="Открыть", command=open_command).pack(side="left", padx=(6, 0))
        ttk.Button(row, text="Сбросить", command=reset_command).pack(side="left", padx=(6, 0))
        terms = list(search_terms or ())
        terms.append(title)
        terms.append(key)
        self._register_search_target(
            tab=tab,
            keywords=terms,
            focus_callback=lambda name=key: self._focus_path_entry(name),
        )

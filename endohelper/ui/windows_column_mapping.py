import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional

from endohelper.core.journal_columns import match_columns
from endohelper.schema import COLUMN_DEFAULTS, COLUMN_KEYS, COLUMN_LABELS


class ColumnMappingWindow(tk.Toplevel):
    def __init__(
        self,
        master,
        headers: List[str],
        current_mapping: Dict[str, str],
        current_cells: Optional[Dict[str, str]] = None,
        on_save=None,
        info_message: str = "",
    ):
        # Инициализировать окно сопоставления колонок.
        super().__init__(master)
        self.title("Настройки — Соответствие колонок")
        self.geometry("660x470")
        self.minsize(610, 450)

        try:
            self.transient(master)
        except Exception:
            pass
        try:
            self.lift()
        except Exception:
            pass
        try:
            self.focus_force()
        except Exception:
            pass

        self.headers = sorted(headers or [], key=str.lower)
        self.current_mapping = dict(COLUMN_DEFAULTS)
        if isinstance(current_mapping, dict):
            for k, v in current_mapping.items():
                if k in self.current_mapping and v:
                    self.current_mapping[k] = str(v).strip()

        self.on_save = on_save
        self.current_cells = current_cells if isinstance(current_cells, dict) else {}
        self._info_var = tk.StringVar(value=str(info_message or "").strip())
        self._warning_var = tk.StringVar(value="")
        self._vars: Dict[str, tk.StringVar] = {}
        self._cell_vars: Dict[str, tk.StringVar] = {}
        self._comboboxes: Dict[str, ttk.Combobox] = {}

        self._build_ui()
        self._suggest_headers()
        for var in (*self._vars.values(), *self._cell_vars.values()):
            var.trace_add("write", self._refresh_header_state)

    def _build_ui(self):
        # Построить интерфейс окна сопоставления.
        pad = {"padx": 10, "pady": 6}

        info = ttk.Label(
            self,
            textvariable=self._info_var,
            foreground="#444",
        )
        info.pack(fill="x", **pad)
        hint = ttk.Label(
            self,
            text="«Старт» — первая ячейка данных (например, A5). Она важнее заголовка.",
            foreground="#555",
        )
        hint.pack(fill="x", **pad)

        warn = ttk.Label(
            self,
            textvariable=self._warning_var,
            foreground="#945500",
            wraplength=585,
        )
        warn.pack(fill="x", **pad)

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=10, pady=6)

        choices = list(dict.fromkeys(self.headers))
        for key in COLUMN_KEYS:
            row = ttk.Frame(body)
            row.pack(fill="x", pady=4)

            ttk.Label(row, text=COLUMN_LABELS.get(key, key), width=18).pack(side="left")

            var = tk.StringVar(value=self.current_mapping.get(key, ""))
            cmb = ttk.Combobox(row, textvariable=var, values=choices, state="normal")
            cmb.pack(side="left", fill="x", expand=True)

            self._vars[key] = var
            self._comboboxes[key] = cmb

            ttk.Label(row, text="Старт:").pack(side="left", padx=(8, 2))
            cell_var = tk.StringVar(value=str(self.current_cells.get(key, "")).strip())
            ent_cell = ttk.Entry(row, textvariable=cell_var, width=8)
            ent_cell.pack(side="left")
            self._cell_vars[key] = cell_var

        btns = ttk.Frame(self)
        btns.pack(fill="x", padx=10, pady=(0, 10))

        ttk.Button(btns, text="Сбросить по умолчанию", command=self._reset_defaults).pack(side="left")
        ttk.Button(btns, text="Отмена", command=self.destroy).pack(side="right")
        ttk.Button(btns, text="Сохранить", command=self._save).pack(side="right", padx=8)

    def _matches(self):
        mapping = {key: var.get() for key, var in self._vars.items()}
        cells = {key: var.get() for key, var in self._cell_vars.items()}
        return match_columns(self.headers, mapping, cells)

    def _suggest_headers(self) -> None:
        matched, _ = self._matches()
        for key, header in matched.items():
            # Не заменять текст, набранный во время фоновой загрузки.
            if self._vars[key].get() == self.current_mapping[key]:
                self._vars[key].set(header)
        self._refresh_header_state()

    def _refresh_header_state(self, *_args) -> None:
        if self.headers:
            matched, ambiguous = self._matches()
            self._info_var.set(
                f"Найдено по заголовкам: {len(matched)}. Проверьте соответствие перед сохранением."
            )
            missing = [
                key for key in COLUMN_KEYS
                if key not in matched and key != "address" and not self._cell_vars[key].get().strip()
            ]
            if ambiguous:
                labels = ", ".join(COLUMN_LABELS[key] for key in ambiguous)
                self._warning_var.set(f"Уточните «Старт» для полей: {labels}.")
            elif missing:
                labels = ", ".join(COLUMN_LABELS[key] for key in missing)
                self._warning_var.set(f"Не найдены: {labels}.")
            else:
                self._warning_var.set("")
            return
        info_message = str(self._info_var.get() or "").strip()
        if info_message:
            if "загружа" in info_message.lower():
                self._warning_var.set("")
                return
            if "не удалось" in info_message.lower():
                self._warning_var.set(info_message)
                return
        self._warning_var.set("Заголовки не найдены (таблица не выбрана или пуста). Введите названия вручную.")

    def set_headers(self, headers: List[str], info_message: str = "") -> None:
        self.headers = sorted(headers or [], key=str.lower)
        self._info_var.set(str(info_message or "").strip())
        self._suggest_headers()
        choices = list(dict.fromkeys(self.headers))
        for cmb in self._comboboxes.values():
            cmb.configure(values=choices)

    def _reset_defaults(self):
        self.current_mapping = dict(COLUMN_DEFAULTS)
        for k in COLUMN_KEYS:
            self._vars[k].set(COLUMN_DEFAULTS.get(k, ""))
            if k in self._cell_vars:
                self._cell_vars[k].set("")
        self._suggest_headers()

    def _save(self):
        # Сохранить текущие значения и закрыть окно.
        new_map = {}
        for k in COLUMN_KEYS:
            v = (self._vars[k].get() or "").strip()
            if v:
                new_map[k] = v
        new_cells = {}
        for k in COLUMN_KEYS:
            v = (self._cell_vars.get(k).get() if k in self._cell_vars else "") or ""
            v = v.strip()
            if v:
                new_cells[k] = v.upper()

        if callable(self.on_save):
            try:
                self.on_save(new_map, new_cells)
            except TypeError:
                self.on_save(new_map)
        self.destroy()

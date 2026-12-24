import os
import tkinter as tk
from tkinter import filedialog, ttk

from endohelper.core.services.doc_templates import template_initial_dir


class SettingsHubPathsMixin:
    def _resolve_initial_dir(self, current_value: str, *, is_file: bool) -> str:
        value = self._to_text(current_value)
        if is_file:
            parent = os.path.dirname(value) if value else ""
            if parent and os.path.isdir(parent):
                return parent
        else:
            if value and os.path.isdir(value):
                return value
            parent = os.path.dirname(value) if value else ""
            if parent and os.path.isdir(parent):
                return parent
        if self._app_dir and os.path.isdir(self._app_dir):
            return self._app_dir
        return os.getcwd()

    def _pick_excel_path(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title="Выбери таблицу",
            initialdir=self._resolve_initial_dir(self.excel_path_var.get(), is_file=True),
            filetypes=[("Таблицы", "*.xlsx *.xlsm *.ods"), ("All files", "*.*")],
        )
        picked = self._to_text(path)
        if picked:
            self.excel_path_var.set(self._normalize_path(picked))

    def _pick_template_path(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title="Выбери шаблон протокола",
            initialdir=template_initial_dir(self._app_dir, self.template_path_var.get()),
            filetypes=[("Шаблоны", "*.doc *.docx *.docm *.dotx *.dotm *.odt"), ("All files", "*.*")],
        )
        picked = self._to_text(path)
        if picked:
            self.template_path_var.set(self._normalize_path(picked))

    def _pick_consent_template_path(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title="Выбери шаблон согласия",
            initialdir=template_initial_dir(self._app_dir, self.consent_template_path_var.get()),
            filetypes=[("Шаблоны", "*.doc *.docx *.docm *.dotx *.dotm *.odt"), ("All files", "*.*")],
        )
        picked = self._to_text(path)
        if picked:
            self.consent_template_path_var.set(self._normalize_path(picked))

    def _pick_texts_dir(self) -> None:
        path = filedialog.askdirectory(
            parent=self,
            title="Выбери папку txt протокола",
            initialdir=self._resolve_initial_dir(self.texts_dir_var.get(), is_file=False),
            mustexist=True,
        )
        picked = self._to_text(path)
        if picked:
            self.texts_dir_var.set(self._normalize_path(picked))

    def _pick_default_save_dir(self) -> None:
        path = filedialog.askdirectory(
            parent=self,
            title="Выбери папку сохранения по умолчанию",
            initialdir=self._resolve_initial_dir(self.default_save_dir_var.get(), is_file=False),
            mustexist=True,
        )
        picked = self._to_text(path)
        if picked:
            self.default_save_dir_var.set(self._normalize_path(picked))

    def _open_current_path(self, variable: tk.StringVar, *, prefer_parent: bool) -> None:
        value = self._to_text(variable.get())
        if not value:
            return
        target = value
        if prefer_parent:
            parent = os.path.dirname(value)
            if parent:
                target = parent
        if callable(self._open_folder_callback):
            self._open_folder_callback(target)

    def _pick_operation_source_excel_path(self, index=None) -> None:
        if index is None:
            index = self._current_operation_source_index()
        if index is None:
            return
        excel_vars = list(getattr(self, "operation_source_excel_vars", []) or [])
        if int(index) < 0 or int(index) >= len(excel_vars):
            return
        path = filedialog.askopenfilename(
            parent=self,
            title="Выбери таблицу базы операции",
            initialdir=self._resolve_initial_dir(excel_vars[int(index)].get(), is_file=True),
            filetypes=[("Таблицы", "*.xlsx *.xlsm *.ods"), ("All files", "*.*")],
        )
        picked = self._to_text(path)
        if picked:
            current = self._get_operation_source_item(int(index))
            current["excel_path"] = self._normalize_path(picked)
            self._set_operation_source_item(int(index), current)
            self._on_values_changed()

    def _open_operation_source_path(self, index: int) -> None:
        excel_vars = list(getattr(self, "operation_source_excel_vars", []) or [])
        if int(index) < 0 or int(index) >= len(excel_vars):
            return
        self._open_current_path(excel_vars[int(index)], prefer_parent=True)

    def _open_operation_source_sheet_selector(self, index=None) -> None:
        if index is None:
            index = self._current_operation_source_index()
        if index is None:
            return
        excel_vars = list(getattr(self, "operation_source_excel_vars", []) or [])
        sheet_vars = list(getattr(self, "operation_source_sheet_name_vars", []) or [])
        active_vars = list(getattr(self, "operation_source_use_active_vars", []) or [])
        if int(index) < 0 or int(index) >= len(excel_vars):
            return
        table_path = self._to_text(excel_vars[int(index)].get())
        if not table_path or not os.path.exists(table_path):
            return
        try:
            from endohelper.core.services.sheet_service import (
                build_sheet_selector_ui_state,
                load_sheet_selector_data,
                pick_initial_sheet_name,
                resolve_sheet_selection_save,
            )
        except Exception:
            return
        try:
            selector_data = load_sheet_selector_data(table_path)
        except Exception:
            return

        names = selector_data.names
        is_excel = selector_data.is_excel

        win = tk.Toplevel(self)
        win.title("Лист таблицы")
        win.geometry("560x240")
        win.transient(self)

        frm = ttk.Frame(win)
        frm.pack(fill="both", expand=True, padx=12, pady=12)
        ttk.Label(frm, text="Выбери лист таблицы:").pack(anchor="w")
        cmb = ttk.Combobox(frm, values=names, state="readonly", width=70)
        cmb.pack(fill="x", pady=(6, 10))
        cmb.set(pick_initial_sheet_name(names, sheet_vars[int(index)].get()))

        state = build_sheet_selector_ui_state(
            is_excel=is_excel,
            use_active_sheet=bool(active_vars[int(index)].get()) if int(index) < len(active_vars) else False,
        )
        local_use_active = tk.BooleanVar(master=win, value=state.use_active_sheet)
        cmb.configure(state=state.combobox_state)

        if state.show_active_checkbox:
            chk = ttk.Checkbutton(frm, text="Использовать активный лист Excel", variable=local_use_active)
            chk.pack(anchor="w", pady=(4, 8))

            def _sync_state():
                ui = build_sheet_selector_ui_state(is_excel=is_excel, use_active_sheet=bool(local_use_active.get()))
                cmb.configure(state=ui.combobox_state)

            local_use_active.trace_add("write", lambda *_: _sync_state())
            _sync_state()

        def _apply_and_close():
            try:
                result = resolve_sheet_selection_save(
                    names=names,
                    chosen_sheet_name=cmb.get(),
                    use_active_sheet=bool(local_use_active.get()),
                    is_excel=is_excel,
                )
            except Exception:
                win.destroy()
                return
            if int(index) < len(sheet_vars):
                sheet_vars[int(index)].set(result.sheet_name)
            if int(index) < len(active_vars):
                active_vars[int(index)].set(result.use_active_sheet)
            win.destroy()

        row = ttk.Frame(frm)
        row.pack(fill="x", pady=(10, 0))
        ttk.Button(row, text="Сохранить", command=_apply_and_close).pack(side="right")
        ttk.Button(row, text="Отмена", command=win.destroy).pack(side="right", padx=(0, 8))

"""Компактный конструктор находок профиля."""
from __future__ import annotations

import copy
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Any, Dict, List, Optional, Tuple

from endohelper.core.finding_builder_rules import parse_options, preview_form, suggest_key
from endohelper.ui.compact_dialogs import BACK, INK, NAVY, TEAL, WHITE, button

FIELD_TYPES = (("choice", "Список выбора"), ("number", "Число"),
               ("text", "Текст"), ("check", "Флажок"))
TYPE_LABELS = dict(FIELD_TYPES)
TYPE_CODES = {label: code for code, label in FIELD_TYPES}
ACTION_TYPES = (("append", "Дописать в описание"),
                ("paragraph", "Заменить основной абзац"),
                ("phrase", "Заменить точную фразу"),
                ("conclusion", "Только заключение"))
ACTION_LABELS = dict(ACTION_TYPES)
ACTION_CODES = {label: code for code, label in ACTION_TYPES}


class FindingBuilder(tk.Toplevel):
    """Окно редактирования форм находок и их шаблонов."""

    def __init__(self, parent: tk.Misc, titles: Dict[str, str],
                 forms: Dict[str, Dict[str, dict]], reserved: Dict[str, set],
                 on_save: Any, parameters: bool = False,
                 classifications: bool = False) -> None:
        super().__init__(parent)
        self.parent = parent
        self.titles = dict(titles or {})
        self.forms = copy.deepcopy(forms or {})
        self.reserved = {k: set(v or ()) for k, v in (reserved or {}).items()}
        self.on_save = on_save
        self.classifications = bool(classifications)
        self.parameters = bool(parameters) or self.classifications
        self._display_sections = list(self.titles)
        self.section = self._display_sections[0] if self._display_sections else ""
        self.current_key: Optional[str] = None
        self.field_index: Optional[int] = None
        self._loading = False
        self._dirty = False
        self._auto_key = False
        self._closing = False
        self.title("EndoHelper — Конструктор классификаций" if self.classifications
                   else "EndoHelper — Параметры исследования" if self.parameters
                   else "EndoHelper — Конструктор находок")
        self.configure(bg=BACK)
        self.transient(parent.winfo_toplevel())
        self.resizable(False, False)
        self._build()
        self._fill_titles()
        self._show_section(self.section, force=True)
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.bind("<Escape>", lambda _e: self.cancel())
        self._center()
        self.update_idletasks()
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def _center(self) -> None:
        width = min(940, max(820, self.winfo_screenwidth() - 40))
        height = min(670, max(560, self.winfo_screenheight() - 90))
        x = max(0, (self.winfo_screenwidth() - width) // 2)
        y = max(0, (self.winfo_screenheight() - height - 30) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build(self) -> None:
        bar = tk.Frame(self, bg=NAVY, padx=12, pady=7)
        bar.pack(fill="x")
        tk.Label(bar, text=("Классификации" if self.classifications else
                            "Параметры исследования" if self.parameters
                            else "Конструктор находок"), bg=NAVY, fg=WHITE,
                 font=("Segoe UI", -17, "bold")).pack(side="left")
        tk.Label(bar, text=("Поля, варианты и живой предпросмотр" if self.classifications else
                            "Поля, действия и предпросмотр" if self.parameters
                            else "Поля, шаблоны и живой предпросмотр"), bg=NAVY,
                 fg="#bfe3e0", font=("Segoe UI", -12)).pack(side="left", padx=12)
        self.advanced = tk.BooleanVar(self, value=self.parameters)
        if not self.parameters:
            self.advanced_button = ttk.Checkbutton(
                bar, text="Дополнительно", variable=self.advanced,
                command=self._show_field_settings)
            self.advanced_button.pack(side="right")
        foot = tk.Frame(self, bg=WHITE, padx=12, pady=6)
        foot.pack(side="bottom", fill="x")
        self.status = tk.Label(foot, text="", bg=WHITE, fg="#8a3b19",
                               font=("Segoe UI", -12), anchor="w")
        self.status.configure(wraplength=620, justify="left")
        self.status.pack(side="left", fill="x", expand=True)
        button(foot, "Сохранить", self.save, True).pack(side="right")
        button(foot, "Отмена", self.cancel).pack(side="right", padx=6)
        body = tk.Frame(self, bg=BACK, padx=8, pady=6)
        body.pack(fill="both", expand=True)
        self._build_left(body)
        self._build_right(body)

    def _build_left(self, body: tk.Frame) -> None:
        left = tk.Frame(body, width=250, bg=WHITE, padx=9, pady=8,
                        highlightbackground="#cfdee6", highlightthickness=1)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        tk.Label(left, text="Отдел", bg=WHITE, fg=NAVY,
                 font=("Segoe UI", -13, "bold")).pack(anchor="w")
        self.section_display = tk.StringVar(self)
        self.section_combo = ttk.Combobox(left, textvariable=self.section_display,
                                          state="readonly", width=24,
                                          font=("Segoe UI", -13))
        self.section_combo.pack(fill="x", pady=(3, 9))
        self.section_combo.bind("<<ComboboxSelected>>", self._on_section_selected)
        self.section_combo.bind("<MouseWheel>", lambda _e: "break")
        tk.Label(left, text=("Классификации отдела" if self.classifications else
                             "Параметры отдела" if self.parameters
                             else "Находки профиля"), bg=WHITE, fg=NAVY,
                 font=("Segoe UI", -13, "bold")).pack(anchor="w")
        frame = tk.Frame(left, bg=WHITE)
        frame.pack(fill="both", expand=True, pady=(4, 0))
        self.form_list = tk.Listbox(frame, width=1, height=1, exportselection=False,
                                    activestyle="none", bd=0, font=("Segoe UI", -13),
                                    fg=INK, bg="#f7fafb", selectbackground=TEAL,
                                    selectforeground=WHITE, highlightthickness=1,
                                    highlightbackground="#cfdee6")
        scroll = ttk.Scrollbar(frame, command=self.form_list.yview)
        scroll.pack(side="right", fill="y")
        self.form_list.configure(yscrollcommand=scroll.set)
        self.form_list.pack(fill="both", expand=True)
        self.form_list.bind("<<ListboxSelect>>", self._on_form_selected)
        row = tk.Frame(left, bg=WHITE)
        row.pack(fill="x", pady=(6, 0))
        button(row, "+ Новый" if self.parameters else "+ Новая",
               self.add_form).pack(side="left", fill="x", expand=True)
        button(row, "Копия", self.copy_form).pack(side="left", fill="x", expand=True, padx=4)
        button(row, "Удалить", self.delete_form).pack(side="left", fill="x", expand=True)
        for control in row.winfo_children():
            if isinstance(control, tk.Button):
                control.configure(padx=5)
        example = ("Пример «Степень»" if self.classifications else
                   "Пример «Способ осмотра»" if self.parameters
                   else "Пример «Полип»")
        button(left, example, self.add_example).pack(fill="x", pady=(6, 0))
        hint = ("Первое поле — флажок или список выбора. Дополнительные поля "
                "заполняются при выборе пользователем." if self.parameters else
                "Выберите поле, поставьте курсор в описание или заключение "
                "и нажмите «Вставить поле». Ключ, условия и склонение доступны "
                "в разделе «Дополнительно».")
        tk.Label(left, text=hint, bg=WHITE, fg="#486678", justify="left",
                 wraplength=222, font=("Segoe UI", -12)).pack(anchor="w", pady=(8, 0))

    def _build_right(self, body: tk.Frame) -> None:
        right = tk.Frame(body, bg=WHITE, padx=10, pady=8,
                         highlightbackground="#cfdee6", highlightthickness=1)
        right.pack(side="left", fill="both", expand=True, padx=(8, 0))
        self._build_fields(right)
        self._build_templates(right)

    def _build_fields(self, right: tk.Frame) -> None:
        name_row = tk.Frame(right, bg=WHITE)
        name_row.pack(fill="x")
        tk.Label(name_row, text="Название", bg=WHITE, fg=NAVY,
                 font=("Segoe UI", -13, "bold")).pack(side="left")
        self.name_var = tk.StringVar(self)
        self.name_entry = ttk.Entry(name_row, textvariable=self.name_var,
                                    font=("Segoe UI", -14))
        self.name_entry.pack(side="left", fill="x", expand=True, padx=(8, 0))
        self.name_var.trace_add("write", self._on_name_changed)
        self.name_entry.bind("<FocusOut>", lambda _e: self._commit_name(quiet=True))
        if self.parameters:
            self._build_action(right)
        head = tk.Frame(right, bg=WHITE)
        head.pack(fill="x", pady=(7, 3))
        tk.Label(head, text="Поля формы", bg=WHITE, fg=NAVY,
                 font=("Segoe UI", -13, "bold")).pack(side="left")
        for text, cmd in (("↓", lambda: self.move_field(1)),
                          ("↑", lambda: self.move_field(-1)),
                          ("Удалить", self.delete_field),
                          ("Изменить", self.edit_field),
                          ("+ Поле", self.add_field)):
            button(head, text, cmd).pack(side="right", padx=(3, 0))
        field_box = tk.Frame(right)
        field_box.pack(fill="x")
        self.field_list = tk.Listbox(field_box,
                                     height=4 if self.parameters else 5,
                                     exportselection=False,
                                     activestyle="none", bd=0, font=("Segoe UI", -13),
                                     fg=INK, bg="#f7fafb", selectbackground=TEAL,
                                     selectforeground=WHITE, highlightthickness=1,
                                     highlightbackground="#cfdee6")
        scroll = ttk.Scrollbar(field_box, command=self.field_list.yview)
        scroll.pack(side="right", fill="y")
        self.field_list.configure(yscrollcommand=scroll.set)
        self.field_list.pack(fill="x", expand=True)
        self.field_list.bind("<<ListboxSelect>>", self._on_field_selected)
        self.field_list.bind("<Double-1>", lambda _e: self.edit_field())
        props = tk.Frame(right, bg=WHITE)
        props.pack(fill="x", pady=(5, 0))
        props.columnconfigure(1, weight=1)
        props.columnconfigure(3, weight=1)
        self.label_var = tk.StringVar(self)
        self.key_var = tk.StringVar(self)
        self.type_var = tk.StringVar(self)
        self.options_var = tk.StringVar(self)
        self.required_var = tk.BooleanVar(self, value=False)
        self._prop_widgets: List[tk.Widget] = []
        self.label_entry = self._prop_entry(props, "Подпись", self.label_var, 0, 0)
        self.key_entry = self._prop_entry(props, "Ключ", self.key_var, 0, 2)
        self._key_widgets = self._prop_widgets[-2:]
        tk.Label(props, text="Тип", bg=WHITE, fg=NAVY,
                 font=("Segoe UI", -12)).grid(row=1, column=0, sticky="w", pady=2)
        self.type_combo = ttk.Combobox(props, textvariable=self.type_var, state="readonly",
                                       values=[label for _code, label in FIELD_TYPES],
                                       font=("Segoe UI", -13), width=18)
        self.type_combo.grid(row=1, column=1, sticky="ew", padx=(5, 8), pady=2)
        self.required_check = ttk.Checkbutton(props, text="Обязательное",
                                              variable=self.required_var)
        self.required_check.grid(row=1, column=2, columnspan=2, sticky="w", pady=2)
        self.options_entry = self._prop_entry(
            props, "Варианты (через ;)", self.options_var, 2, 0)
        self._option_widgets = self._prop_widgets[-2:]
        for var, handler in ((self.label_var, self._on_prop_changed),
                             (self.key_var, self._on_key_changed),
                             (self.type_var, self._on_prop_changed),
                             (self.options_var, self._on_prop_changed),
                             (self.required_var, self._on_prop_changed)):
            var.trace_add("write", handler)
        self.type_combo.bind("<MouseWheel>", lambda _e: "break")

    def _show_field_settings(self) -> None:
        """Показывает настройки, которые нужны для выбранного поля."""
        if self.parameters:
            return
        advanced = self.advanced.get()
        for widget in self._key_widgets:
            if advanced:
                widget.grid()
            else:
                widget.grid_remove()
        self.label_entry.grid_configure(columnspan=1 if advanced else 3)
        for widget in self._option_widgets:
            if self.type_var.get() == TYPE_LABELS["choice"]:
                widget.grid()
            else:
                widget.grid_remove()
        if advanced:
            self.extra_tools.pack(side="right")
        else:
            self.extra_tools.pack_forget()

    def _build_action(self, right: tk.Frame) -> None:
        row = tk.Frame(right, bg=WHITE)
        row.pack(fill="x", pady=(6, 0))
        tk.Label(row, text="Действие", bg=WHITE, fg=NAVY,
                 font=("Segoe UI", -12)).pack(side="left")
        self.action_var = tk.StringVar(self)
        self.phrase_var = tk.StringVar(self)
        self.action_combo = ttk.Combobox(
            row, textvariable=self.action_var, state="readonly", width=23,
            values=[label for _code, label in ACTION_TYPES], font=("Segoe UI", -12))
        self.action_combo.pack(side="left", padx=(5, 8))
        self.action_combo.bind("<MouseWheel>", lambda _e: "break")
        tk.Label(row, text="Исходная фраза", bg=WHITE, fg=NAVY,
                 font=("Segoe UI", -12)).pack(side="left")
        self.phrase_entry = ttk.Entry(row, textvariable=self.phrase_var,
                                      font=("Segoe UI", -12))
        self.phrase_entry.pack(side="left", fill="x", expand=True, padx=(5, 0))
        self.action_var.trace_add("write", self._on_action_changed)
        self.phrase_var.trace_add("write", self._on_target_changed)

    def _sync_phrase_enabled(self, enabled: bool) -> None:
        if not self.parameters:
            return
        active = enabled and ACTION_CODES.get(self.action_var.get()) == "phrase"
        self.phrase_entry.configure(state="normal" if active else "disabled")

    def _on_action_changed(self, *_args: Any) -> None:
        form = self._current_form()
        if self._loading or form is None:
            return
        code = ACTION_CODES.get(self.action_var.get(), "append")
        form["action"] = code
        if code == "phrase":
            form["target"] = self.phrase_var.get()
        else:
            form.pop("target", None)
            if self.phrase_var.get():
                was = self._loading
                self._loading = True
                try:
                    self.phrase_var.set("")
                finally:
                    self._loading = was
        self._sync_phrase_enabled(True)
        self._update_preview()
        self._mark_dirty()

    def _on_target_changed(self, *_args: Any) -> None:
        form = self._current_form()
        if self._loading or form is None:
            return
        if ACTION_CODES.get(self.action_var.get()) == "phrase":
            form["target"] = self.phrase_var.get()
            self._update_preview()
            self._mark_dirty()

    def _prop_entry(self, parent: tk.Frame, caption: str, var: tk.StringVar,
                    row: int, col: int) -> ttk.Entry:
        label = tk.Label(parent, text=caption, bg=WHITE, fg=NAVY,
                         font=("Segoe UI", -12))
        label.grid(row=row, column=col, sticky="w", pady=2)
        entry = ttk.Entry(parent, textvariable=var, font=("Segoe UI", -13))
        if row == 2:
            entry.grid(row=row, column=1, columnspan=3, sticky="ew",
                       padx=(5, 0), pady=2)
        else:
            entry.grid(row=row, column=col + 1, sticky="ew",
                       padx=(5, 8), pady=2)
        self._prop_widgets.extend((label, entry))
        return entry

    def _build_templates(self, right: tk.Frame) -> None:
        tool = tk.Frame(right, bg=WHITE)
        tool.pack(fill="x", pady=(8, 2))
        tk.Label(tool, text="Шаблоны", bg=WHITE, fg=NAVY,
                 font=("Segoe UI", -13, "bold")).pack(side="left")
        self.target_var = tk.StringVar(self, value="Описание")
        target = ttk.Combobox(tool, textvariable=self.target_var, state="readonly",
                              values=("Описание", "Заключение"), width=11,
                              font=("Segoe UI", -12))
        target.pack(side="left", padx=(8, 6))
        target.bind("<MouseWheel>", lambda _e: "break")
        self.extra_tools = tk.Frame(tool, bg=WHITE)
        self.extra_tools.pack(side="right")
        button(self.extra_tools, "Склонение", self.insert_declension).pack(side="right")
        button(self.extra_tools, "Если заполнено", self.insert_condition).pack(side="right", padx=4)
        button(tool, "Поле" if self.parameters else "Вставить поле",
               self.insert_field_token).pack(side="right")
        desc_caption = ("Описание (необязательно для «Только заключение»)"
                        if self.parameters else "Описание (обязательно)")
        self.desc_text = self._template_text(right, desc_caption,
                                             2 if self.parameters else 3)
        self.concl_text = self._template_text(right, "Заключение", 2)
        for text in (self.desc_text, self.concl_text):
            text.bind("<FocusIn>", self._on_text_focus)
            text.bind("<<Modified>>", self._on_text_modified)
        tk.Label(right, text="Предпросмотр с демо-значениями", bg=WHITE, fg=TEAL,
                 font=("Segoe UI", -12, "bold")).pack(anchor="w", pady=(6, 1))
        self.preview_desc = self._preview_box(right, 2 if self.parameters else 3)
        self.preview_concl = self._preview_box(right, 2)

    def _template_text(self, parent: tk.Frame, caption: str, height: int) -> tk.Text:
        tk.Label(parent, text=caption, bg=WHITE, fg=NAVY,
                 font=("Segoe UI", -12, "bold")).pack(anchor="w", pady=(4, 1))
        wrap = tk.Frame(parent, bg=WHITE)
        wrap.pack(fill="x")
        text = tk.Text(wrap, height=height, width=1, wrap="word", undo=True,
                       font=("Segoe UI", -13), fg=INK, bg=WHITE, padx=6, pady=3,
                       bd=0, highlightthickness=1, highlightbackground="#bccdd7",
                       highlightcolor=TEAL)
        scroll = ttk.Scrollbar(wrap, command=text.yview)
        scroll.pack(side="right", fill="y")
        text.configure(yscrollcommand=scroll.set)
        text.pack(fill="x", expand=True)
        return text

    def _preview_box(self, parent: tk.Frame, height: int) -> tk.Text:
        box = tk.Text(parent, height=height, width=1, wrap="word", state="disabled",
                      font=("Segoe UI", -12), fg=INK, bg="#f7fafb", padx=6, pady=2,
                      bd=0, highlightthickness=1, highlightbackground="#dbe7ed")
        box.pack(fill="x", pady=(0, 2))
        return box

    def _fill_titles(self) -> None:
        self.section_combo.configure(
            values=[self.titles[s] for s in self._display_sections])
        if self.section in self.titles:
            self.section_display.set(self.titles[self.section])

    def _on_section_selected(self, _event: Any = None) -> None:
        title = self.section_display.get()
        section = next((s for s in self._display_sections
                        if self.titles[s] == title), self.section)
        if section == self.section:
            return
        if not self._commit_name():
            self.section_display.set(self.titles.get(self.section, ""))
            return
        self._show_section(section)

    def _show_section(self, section: str, force: bool = False) -> None:
        if not force and section == self.section and self.current_key:
            return
        self.section = section
        if section in self.titles:
            self.section_display.set(self.titles[section])
        keys = list(self.forms.get(section, {}).keys())
        self.current_key = keys[0] if keys else None
        self._refresh_form_list()
        self._load_form()

    def _refresh_form_list(self) -> None:
        self._loading = True
        try:
            self.form_list.delete(0, "end")
            keys = list(self.forms.get(self.section, {}).keys())
            for key in keys:
                self.form_list.insert("end", key)
            if self.current_key in keys:
                index = keys.index(self.current_key)
                self.form_list.selection_clear(0, "end")
                self.form_list.selection_set(index)
                self.form_list.see(index)
        finally:
            self._loading = False

    def _on_form_selected(self, _event: Any = None) -> None:
        if self._loading:
            return
        keys = list(self.forms.get(self.section, {}).keys())
        sel = self.form_list.curselection()
        if not sel or sel[0] >= len(keys):
            return
        key = keys[sel[0]]
        if key == self.current_key:
            return
        if not self._commit_name():
            old = self.current_key
            self._refresh_form_list()
            if old in keys:
                self.form_list.selection_set(keys.index(old))
            return
        self.current_key = key
        self._refresh_form_list()
        self._load_form()

    def _forms_for_section(self) -> Dict[str, dict]:
        return self.forms.setdefault(self.section, {})

    def _unique_name(self, base: str, section: str) -> str:
        taken = {n.casefold() for n in self.forms.get(section, {})}
        taken.update(n.casefold() for n in self.reserved.get(section, set()))
        if base.casefold() not in taken:
            return base
        number = 2
        while f"{base} {number}".casefold() in taken:
            number += 1
        return f"{base} {number}"

    def _load_form(self, select_field: Optional[int] = 0) -> None:
        form = self._current_form()
        self._loading = True
        try:
            self.name_var.set(self.current_key or "")
            for widget in (self.desc_text, self.concl_text):
                widget.configure(state="normal")
            if self.parameters:
                if form is None:
                    self.action_var.set("")
                    self.phrase_var.set("")
                else:
                    code = str(form.setdefault("action", "append") or "append")
                    self.action_var.set(
                        ACTION_LABELS.get(code, ACTION_LABELS["append"]))
                    self.phrase_var.set(
                        str(form.get("target", "") or "") if code == "phrase" else "")
            if form is None:
                self.field_list.delete(0, "end")
                for widget in (self.desc_text, self.concl_text):
                    widget.delete("1.0", "end")
                    widget.edit_modified(False)
                    widget.edit_reset()
                self._load_field_props(None)
                self._set_enabled(False)
            else:
                form.setdefault("fields", [])
                for widget, key in ((self.desc_text, "description"),
                                    (self.concl_text, "conclusion")):
                    widget.delete("1.0", "end")
                    widget.insert("1.0", str(form.get(key, "") or ""))
                    widget.edit_modified(False)
                    widget.edit_reset()
                self._refresh_field_list(select_field)
                self._set_enabled(True)
        finally:
            self._loading = False
        self._update_preview()

    def _current_form(self) -> Optional[dict]:
        if self.current_key is None:
            return None
        return self.forms.get(self.section, {}).get(self.current_key)

    def _set_enabled(self, enabled: bool) -> None:
        self.name_entry.configure(state="normal" if enabled else "disabled")
        for widget in self._prop_widgets:
            if isinstance(widget, ttk.Entry):
                widget.configure(state="normal" if enabled else "disabled")
        self.type_combo.configure(state="readonly" if enabled else "disabled")
        self.required_check.configure(state="normal" if enabled else "disabled")
        for widget in (self.desc_text, self.concl_text):
            widget.configure(state="normal" if enabled else "disabled")
        if self.parameters:
            self.action_combo.configure(state="readonly" if enabled else "disabled")
            self._sync_phrase_enabled(enabled)

    def _on_name_changed(self, *_args: Any) -> None:
        if self._loading or self.current_key is None:
            return
        self._mark_dirty()
        if self._current_form() is not None:
            self._update_preview()

    def _commit_name(self, quiet: bool = False) -> bool:
        if self.current_key is None:
            return True
        self._sync_texts_now(mark=False)
        new = self.name_var.get().strip()
        old = self.current_key
        if not new:
            return self._name_error(
                "Введите название классификации." if self.classifications else
                "Введите название параметра." if self.parameters
                else "Введите название находки.", quiet)
        if new == old:
            return True
        section_forms = self._forms_for_section()
        reserved = {str(n).casefold() for n in self.reserved.get(self.section, set())}
        if new.casefold() in reserved:
            return self._name_error(
                f"Название «{new}» уже занято обычным модулем отдела.", quiet)
        for key in section_forms:
            if key != old and key.casefold() == new.casefold():
                return self._name_error(
                    (f"Классификация с названием «{new}» уже есть в отделе."
                     if self.classifications else
                     f"Параметр с названием «{new}» уже есть в отделе."
                     if self.parameters else
                     f"Находка с названием «{new}» уже есть в отделе."), quiet)
        updated = {}
        for key, value in list(section_forms.items()):
            updated[new if key == old else key] = value
        self.forms[self.section] = updated
        self.current_key = new
        self._loading = True
        try:
            self.name_var.set(new)
        finally:
            self._loading = False
        self._mark_dirty()
        self._refresh_form_list()
        return True

    def _name_error(self, message: str, quiet: bool) -> bool:
        self._show_status(message)
        if not quiet:
            messagebox.showwarning(
                "Название классификации" if self.classifications else
                "Название параметра" if self.parameters else "Название находки",
                message, parent=self)
        return False

    def add_form(self) -> None:
        if not self._commit_name():
            return
        section_forms = self._forms_for_section()
        if self.parameters:
            name = self._unique_name("Новая классификация" if self.classifications
                                     else "Новый параметр", self.section)
            section_forms[name] = {
                "fields": [{"key": "value", "label": "Отмечено",
                            "type": "check", "required": False}],
                "description": "[value]", "conclusion": "", "action": "append"}
        else:
            name = self._unique_name("Новая находка", self.section)
            section_forms[name] = {"fields": [], "description": "", "conclusion": ""}
        self.current_key = name
        self._refresh_form_list()
        self._load_form()
        self._mark_dirty()
        self.name_entry.focus_set()
        self.name_entry.selection_range(0, "end")

    def copy_form(self) -> None:
        form = self._current_form()
        if form is None:
            self._show_status("Сначала выберите классификацию для копирования."
                              if self.classifications else
                              "Сначала выберите параметр для копирования."
                              if self.parameters
                              else "Сначала выберите находку для копирования.")
            return
        if not self._commit_name():
            return
        base = (self.current_key or ("Классификация" if self.classifications else
                                     "Параметр" if self.parameters else "Находка")) + " — копия"
        name = self._unique_name(base, self.section)
        self._forms_for_section()[name] = copy.deepcopy(form)
        self.current_key = name
        self._refresh_form_list()
        self._load_form()
        self._mark_dirty()

    def delete_form(self) -> None:
        if self.current_key is None:
            return
        section_forms = self._forms_for_section()
        keys = list(section_forms)
        index = keys.index(self.current_key)
        section_forms.pop(self.current_key, None)
        if not section_forms:
            self.current_key = None
        else:
            self.current_key = keys[index + 1] if index + 1 < len(keys) else keys[index - 1]
        self._refresh_form_list()
        self._load_form()
        self._mark_dirty()

    def add_example(self) -> None:
        if not self._commit_name():
            return
        if self.classifications:
            name = self._unique_name("Степень", self.section)
            example = {
                "fields": [
                    {"key": "grade", "label": "Степень", "type": "choice",
                     "options": ["I", "II", "III"], "required": True},
                    {"key": "note", "label": "Примечание", "type": "text"},
                ],
                "description": "Классификация: [grade][?note] ([note])[/note].",
                "conclusion": "Классификация: [grade].", "action": "append"}
        elif self.parameters:
            name = self._unique_name("Способ осмотра", self.section)
            example = {
                "fields": [
                    {"key": "method", "label": "Способ осмотра", "type": "choice",
                     "options": ["осмотр", "осмотр с седацией"], "required": True},
                    {"key": "note", "label": "Заметка", "type": "text"},
                ],
                "description": "[method][?note] [note][/note]",
                "conclusion": "", "action": "append"}
        else:
            name = self._unique_name("Полип", self.section)
            example = {
                "fields": [
                    {"key": "site", "label": "Локализация", "type": "choice",
                     "options": ["в антральном отделе", "в теле желудка", "в дне желудка"],
                     "required": True},
                    {"key": "count", "label": "Количество", "type": "number", "required": True},
                    {"key": "size", "label": "Размер до, мм", "type": "number", "required": True},
                    {"key": "shape", "label": "Форма", "type": "choice",
                     "options": ["округлой формы", "овальной формы", "неправильной формы"]},
                    {"key": "biopsy", "label": "Биопсия", "type": "check"},
                    {"key": "note", "label": "Дополнение", "type": "text"},
                ],
                "description": "Локализация — [site]. Количество — [count|полип|полипа|полипов]"
                               "[?shape] [shape][/shape], размер до [size] мм."
                               "[?biopsy] Выполнена биопсия.[/biopsy][?note] [note][/note]",
                "conclusion": "[count|полип|полипа|полипов] [site], до [size] мм.",
            }
        self._forms_for_section()[name] = example
        self.current_key = name
        self._refresh_form_list()
        self._load_form()
        self._mark_dirty()

    def _field_caption(self, index: int, field: dict) -> str:
        label = str(field.get("label", "") or field.get("key", "")).strip()
        kind = TYPE_LABELS.get(str(field.get("type", "text")), "Текст")
        mark = " *" if field.get("required") else ""
        return f"{index + 1}. {label or '(без подписи)'}  ·  {kind}{mark}"

    def _refresh_field_list(self, select_index: Optional[int] = 0) -> None:
        form = self._current_form()
        fields = form.get("fields", []) if form else []
        was_loading = self._loading
        self._loading = True
        try:
            self.field_list.delete(0, "end")
            for index, field in enumerate(fields):
                self.field_list.insert("end", self._field_caption(index, field))
            if not fields:
                self.field_index = None
                self._load_field_props(None)
                return
            if select_index is None:
                select_index = self.field_index if self.field_index is not None else 0
            index = max(0, min(int(select_index), len(fields) - 1))
            self.field_index = index
            self.field_list.selection_set(index)
            self.field_list.see(index)
            self.field_list.see(index)
            self._load_field_props(fields[index])
        finally:
            self._loading = was_loading

    def _update_field_item(self) -> None:
        form = self._current_form()
        if form is None or self.field_index is None:
            return
        fields = form.get("fields", [])
        if self.field_index >= len(fields):
            return
        self.field_list.delete(self.field_index)
        self.field_list.insert(self.field_index,
                               self._field_caption(self.field_index,
                                                   fields[self.field_index]))
        self.field_list.selection_set(self.field_index)

    def _load_field_props(self, field: Optional[dict]) -> None:
        was_loading = self._loading
        self._loading = True
        try:
            if field is None:
                self.label_var.set("")
                self.key_var.set("")
                self.type_var.set("")
                self.options_var.set("")
                self.required_var.set(False)
                self._auto_key = False
                return
            self.label_var.set(str(field.get("label", "")))
            self.key_var.set(str(field.get("key", "")))
            kind = str(field.get("type", "text"))
            self.type_var.set(TYPE_LABELS.get(kind, "Текст"))
            options = field.get("options", []) if kind == "choice" else []
            self.options_var.set("; ".join(str(x) for x in options or []))
            self.required_var.set(bool(field.get("required", False)))
            self._auto_key = False
        finally:
            self._loading = was_loading
            self._show_field_settings()

    def _on_field_selected(self, _event: Any = None) -> None:
        if self._loading:
            return
        form = self._current_form()
        sel = self.field_list.curselection()
        if form is None or not sel:
            return
        fields = form.get("fields", [])
        if sel[0] >= len(fields) or sel[0] == self.field_index:
            return
        self.field_index = sel[0]
        self._load_field_props(fields[self.field_index])

    def _on_key_changed(self, *_args: Any) -> None:
        form = self._current_form()
        if self._loading or form is None or self.field_index is None:
            return
        fields = form.get("fields", [])
        if self.field_index >= len(fields):
            return
        self._auto_key = False
        fields[self.field_index]["key"] = self.key_var.get().strip()
        self._update_field_item()
        self._update_preview()
        self._mark_dirty()

    def _on_prop_changed(self, variable: str, *_args: Any) -> None:
        form = self._current_form()
        if self._loading or form is None or self.field_index is None:
            return
        fields = form.get("fields", [])
        if self.field_index >= len(fields):
            return
        field = fields[self.field_index]
        label = self.label_var.get()
        field["label"] = label
        if self._auto_key:
            new_key = suggest_key(label, form, field)
            if new_key != field.get("key"):
                field["key"] = new_key
                was = self._loading
                self._loading = True
                try:
                    self.key_var.set(new_key)
                finally:
                    self._loading = was
        kind = TYPE_CODES.get(self.type_var.get(), "text")
        if kind == "choice":
            # В загруженной форме один вариант может сам содержать «;».
            if field["type"] != kind or variable == str(self.options_var):
                field["options"] = parse_options(self.options_var.get())
        else:
            field.pop("options", None)
        field["type"] = kind
        self._show_field_settings()
        if variable == str(self.required_var):
            field["required"] = bool(self.required_var.get())
        self._update_field_item()
        self._update_preview()
        self._mark_dirty()

    def add_field(self) -> None:
        form = self._current_form()
        if form is None:
            self._show_status("Сначала создайте находку.")
            return
        fields = form.setdefault("fields", [])
        label = "Новое поле"
        field = {"key": suggest_key(label, form), "label": label,
                 "type": "text", "required": False}
        fields.append(field)
        index = len(fields) - 1
        self._refresh_field_list(index)
        self._auto_key = True
        self._update_preview()
        self._mark_dirty()
        self.label_entry.focus_set()
        self.label_entry.selection_range(0, "end")

    def edit_field(self) -> None:
        if self.field_index is None:
            self._show_status("Выберите поле для изменения.")
            return
        self.label_entry.focus_set()
        self.label_entry.selection_range(0, "end")

    def delete_field(self) -> None:
        form = self._current_form()
        if form is None or self.field_index is None:
            return
        fields = form.get("fields", [])
        if self.field_index >= len(fields):
            return
        fields.pop(self.field_index)
        next_index: Optional[int]
        if fields:
            next_index = min(self.field_index, len(fields) - 1)
        else:
            next_index = None
        self.field_index = next_index
        self._refresh_field_list(next_index)
        self._update_preview()
        self._mark_dirty()

    def move_field(self, delta: int) -> None:
        form = self._current_form()
        if form is None or self.field_index is None:
            return
        fields = form.get("fields", [])
        target = self.field_index + delta
        if target < 0 or target >= len(fields):
            return
        fields[self.field_index], fields[target] = fields[target], fields[self.field_index]
        self.field_index = target
        self._refresh_field_list(target)
        self._update_preview()
        self._mark_dirty()

    def _on_text_focus(self, event: Any) -> None:
        widget = event.widget
        self.target_var.set("Описание" if widget is self.desc_text else "Заключение")

    def _target_widget(self) -> tk.Text:
        if self.target_var.get() == "Заключение":
            return self.concl_text
        return self.desc_text

    def _sync_texts_now(self, mark: bool = True) -> None:
        form = self._current_form()
        if form is None or self._loading:
            return
        for key, widget in (("description", self.desc_text), ("conclusion", self.concl_text)):
            text = widget.get("1.0", "end-1c")
            if text != form.get(key, ""):
                form[key] = text
        if mark:
            self._mark_dirty()

    def _on_text_modified(self, event: tk.Event) -> None:
        widget = event.widget
        if not widget.edit_modified():
            return
        widget.edit_modified(False)
        if self._loading or self._current_form() is None:
            return
        self._sync_texts_now()
        self._update_preview()

    def _selected_field(self) -> Optional[dict]:
        form = self._current_form()
        if form is None:
            return None
        fields = form.get("fields", [])
        if self.field_index is not None and self.field_index < len(fields):
            return fields[self.field_index]
        if fields:
            return fields[0]
        return None

    def _insert_snippet(self, snippet: str, select_offset: Optional[int] = None,
                        select_len: int = 0) -> None:
        if self._current_form() is None:
            return
        text = self._target_widget()
        text.configure(state="normal")
        text.insert("insert", snippet)
        if select_offset is not None:
            start = text.index(f"insert-{len(snippet)}c")
            inner_start = text.index(f"{start}+{select_offset}c")
            inner_end = text.index(f"{inner_start}+{select_len}c")
            text.tag_remove("sel", "1.0", "end")
            text.tag_add("sel", inner_start, inner_end)
            text.mark_set("insert", inner_end)
        text.focus_set()
        self._sync_texts_now()
        self._update_preview()

    def insert_field_token(self) -> None:
        field = self._selected_field()
        if field is None:
            self._show_status("Сначала добавьте поле.")
            return
        key = str(field.get("key", "")).strip()
        if not key:
            self._show_status("У поля не задан ключ.")
            return
        self._insert_snippet(f"[{key}]")

    def insert_condition(self) -> None:
        field = self._selected_field()
        if field is None:
            self._show_status("Сначала добавьте поле.")
            return
        key = str(field.get("key", "")).strip()
        if not key:
            self._show_status("У поля не задан ключ.")
            return
        text = self._target_widget()
        ranges = text.tag_ranges("sel")
        if len(ranges) >= 2:
            selected = text.get(ranges[0], ranges[1])
            text.delete(ranges[0], ranges[1])
            text.insert(ranges[0], f"[?{key}]{selected}[/{key}]")
            text.focus_set()
            self._sync_texts_now()
            self._update_preview()
            return
        phrase = "если заполнено"
        snippet = f"[?{key}]{phrase}[/{key}]"
        self._insert_snippet(snippet, len(key) + 3, len(phrase))

    def insert_declension(self) -> None:
        form = self._current_form()
        if form is None:
            self._show_status("Сначала создайте находку.")
            return
        fields = [f for f in form.get("fields", []) if f["type"] == "number"]
        if not fields:
            self._show_status("Сначала добавьте поле-число.")
            return
        selected = self._selected_field()
        default = ""
        if selected and selected.get("type") == "number":
            default = str(selected.get("key", ""))
        if not default:
            default = fields[0]["key"]
        data = self._ask_declension(fields, default)
        if data is None:
            return
        count_key, w1, w2, w5 = data
        self._insert_snippet(f"[{count_key}|{w1}|{w2}|{w5}]")

    def _ask_declension(self, fields: List[dict],
                        default_key: str) -> Optional[Tuple[str, str, str, str]]:
        values = [str(f.get("key", "")) for f in fields if f.get("key")]
        if default_key not in values:
            default_key = values[0] if values else ""
        dlg = tk.Toplevel(self)
        dlg.title("Склонение по числу")
        dlg.configure(bg=WHITE)
        dlg.transient(self)
        dlg.resizable(False, False)
        frame = tk.Frame(dlg, bg=WHITE, padx=14, pady=12)
        frame.pack(fill="both", expand=True)
        tk.Label(frame, text="Число: 1 — полип, 2 — полипа, 5 — полипов",
                 bg=WHITE, fg=NAVY, font=("Segoe UI", -13, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        tk.Label(frame, text="Поле-число", bg=WHITE, fg=NAVY).grid(
            row=1, column=0, sticky="w", pady=3)
        count_var = tk.StringVar(dlg, value=default_key)
        combo = ttk.Combobox(frame, textvariable=count_var, values=values,
                             state="readonly", width=23, font=("Segoe UI", -13))
        combo.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=3)
        entries = []
        for row, (caption, default) in enumerate(
                (("1 (один)", "полип"), ("2 (два)", "полипа"), ("5 (пять)", "полипов")),
                start=2):
            tk.Label(frame, text=caption, bg=WHITE, fg=NAVY).grid(
                row=row, column=0, sticky="w", pady=3)
            var = tk.StringVar(dlg, value=default)
            entry = ttk.Entry(frame, textvariable=var, width=25,
                              font=("Segoe UI", -13))
            entry.grid(row=row, column=1, sticky="ew", padx=(8, 0), pady=3)
            entries.append(var)
        result: List[Tuple[str, str, str, str]] = []

        def accept() -> None:
            key = count_var.get().strip()
            words = [var.get().strip() for var in entries]
            if not key or any(not word for word in words):
                messagebox.showwarning("Склонение", "Заполните поле-число и все три формы.",
                                       parent=dlg)
                return
            result.append((key, words[0], words[1], words[2]))
            dlg.destroy()

        actions = tk.Frame(frame, bg=WHITE)
        actions.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        button(actions, "Вставить", accept, True).pack(side="right")
        button(actions, "Отмена", dlg.destroy).pack(side="right", padx=6)
        dlg.bind("<Escape>", lambda _e: dlg.destroy())
        dlg.bind("<Return>", lambda _e: accept())
        dlg.update_idletasks()
        x = self.winfo_rootx() + max(0, (self.winfo_width() - dlg.winfo_reqwidth()) // 2)
        y = self.winfo_rooty() + max(0, (self.winfo_height() - dlg.winfo_reqheight()) // 2)
        dlg.geometry(f"+{x}+{y}")
        try:
            self.grab_release()
        except tk.TclError:
            pass
        try:
            dlg.grab_set()
        except tk.TclError:
            pass
        dlg.wait_window()
        if self.winfo_exists():
            try:
                self.grab_set()
            except tk.TclError:
                pass
        return result[0] if result else None

    def _update_preview(self) -> None:
        form = self._current_form()
        desc = concl = ""
        if form is not None:
            try:
                desc, concl = preview_form(form, parameters=self.parameters)
                self._show_status("")
            except (ValueError, KeyError, TypeError) as exc:
                self._show_status(str(exc))
        else:
            self._show_status("")
        for box, value in ((self.preview_desc, desc), (self.preview_concl, concl)):
            box.configure(state="normal")
            box.delete("1.0", "end")
            box.insert("1.0", value or "")
            box.configure(state="disabled")

    def _show_status(self, message: str) -> None:
        self.status.configure(text=message, fg="#8a3b19" if message else NAVY)

    def _mark_dirty(self) -> None:
        self._dirty = True

    def save(self) -> None:
        if not self._commit_name():
            return
        try:
            if self.parameters:
                from endohelper.core.exam_parameters import validate_parameter
                check = validate_parameter
            else:
                from endohelper.core.finding_forms import validate_form
                check = validate_form

            for section, section_forms in self.forms.items():
                reserved = {str(n).casefold()
                            for n in self.reserved.get(section, set())}
                for name, form in section_forms.items():
                    if not str(name).strip():
                        raise ValueError(
                            "Название классификации не может быть пустым."
                            if self.classifications else
                            "Название параметра не может быть пустым."
                            if self.parameters else
                            "Название находки не может быть пустым.")
                    if str(name).casefold() in reserved:
                        raise ValueError(
                            f"Название «{name}» уже занято обычным модулем.")
                    check(form)
        except ValueError as exc:
            messagebox.showerror(
                "Проверка классификации" if self.classifications else
                "Проверка параметра" if self.parameters else "Проверка находки",
                str(exc), parent=self)
            return
        try:
            self.on_save(copy.deepcopy(self.forms))
        except (ValueError, OSError) as exc:
            messagebox.showerror("Ошибка сохранения", str(exc), parent=self)
            return
        self._dirty = False
        self._close()

    def cancel(self) -> None:
        if self._closing:
            return
        if self._dirty:
            if not messagebox.askyesno(
                    "Закрыть конструктор",
                    "Изменения не сохранены. Закрыть без сохранения?",
                    parent=self):
                return
        self._close()

    def _close(self) -> None:
        if self._closing:
            return
        self._closing = True
        try:
            self.grab_release()
        except tk.TclError:
            pass
        try:
            self.destroy()
        except tk.TclError:
            pass

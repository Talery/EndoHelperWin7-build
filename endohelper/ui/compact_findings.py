"""Панель модулей активного профиля, включая пользовательские поля и вставки."""
from __future__ import annotations

import json
from functools import partial
import tkinter as tk
from tkinter import ttk, font, messagebox
from typing import Optional

from endohelper.core.exam_parameters import load_parameters, save_parameters
from endohelper.core.classifications import load_classifications, save_classifications
from endohelper.ui.exam_controls import ExamControls
from endohelper.core.finding_forms import (
    FindingModule, decode_rows, encode_rows, load_forms, render_rows, save_forms,
)
from endohelper.ui.finding_forms_bridge import rebuild_finding_modules, reserved_module_names


class FindingsPanel(tk.Frame):
    keys = {"esophagus": "Пищевод", "stomach": "Желудок", "duodenum": "ДПК"}

    def __init__(self, parent, workspace):
        super().__init__(parent, width=292, bg="white", highlightthickness=1,
                         highlightbackground="#cfdee6")
        self.pack_propagate(False)
        self.workspace = workspace
        self.app = a = workspace.app
        self.visible = {}
        self.filling = False
        self.rows = {k: [] for k in self.keys}
        self.groups = {}
        self.labels = {}
        self.font = font.Font(self, family="Segoe UI", size=-14)
        self.query = tk.StringVar(a)
        head = tk.Frame(self, bg="white")
        head.pack(fill="x", padx=10, pady=7)
        tk.Label(head, text="Находки", font=("Segoe UI", -16, "bold"),
                 bg="white", fg="#193b55").pack(side="left")
        self.count = tk.Label(head, bg="#def4ee", fg="#08776b", font=("Segoe UI", -13, "bold"), width=2)
        self.count.pack(side="left", padx=3)
        self.search_btn = tk.Button(head, text="Поиск", command=self.search, cursor="hand2",
                                    font=("Segoe UI", -12),
                                    bg="#edf2f6", fg="#234861", bd=0, padx=5, pady=4)
        self.search_btn.pack(side="right")
        tools = tk.Frame(self, bg="white")
        tools.pack(fill="x", padx=10, pady=(0, 6))
        self.builder_btn = tk.Button(tools, text="Конструктор находок", command=self.open_builder,
                                     font=("Segoe UI", -12),
                                     state="disabled", cursor="hand2", bg="#edf2f6",
                                     fg="#234861", bd=0, padx=5, pady=4)
        self.builder_btn.pack(side="left", fill="x", expand=True, padx=(0, 3))
        self.classifications_btn = tk.Button(tools, text="Классификации",
                                             command=self.open_classification_builder,
                                             font=("Segoe UI", -12),
                                             state="disabled", cursor="hand2", bg="#edf2f6",
                                             fg="#234861", bd=0, padx=5, pady=4)
        self.classifications_btn.pack(side="left", fill="x", expand=True, padx=(3, 0))
        self.input = ttk.Entry(self, textvariable=self.query)
        self.input.bind("<Escape>", lambda e: self.search())
        tk.Frame(self, height=1, bg="#cfdee6").pack(fill="x")
        self.port = tk.Frame(self, bg="white")
        self.port.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(self.port, highlightthickness=0, width=1, height=1, bg="white",
                                yscrollincrement=18)
        bar = ttk.Scrollbar(self.port, command=self.canvas.yview)
        bar.pack(side="right", fill="y")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.configure(yscrollcommand=bar.set)
        self.inner = tk.Frame(self.canvas, bg="white")
        window = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(window, width=e.width))
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        a.bind("<MouseWheel>", self._wheel, add="+")
        self.controls = {}
        a._base_rows_by_section = {}
        for key in self.keys:
            group = tk.Frame(self.inner, bg="white")
            self.groups[key] = group
            header = tk.Frame(group, bg="white")
            header.pack(fill="x", pady=(3, 1))
            reset = tk.Button(header, text="↺", command=lambda k=key: self._reset(k),
                              fg="#486678", bg="white", bd=0, cursor="hand2", padx=4, pady=0, font=("Segoe UI", -16))
            reset.pack(side="right")
            a._attach_tooltip(reset, "Сбросить только этот отдел")
            label = tk.Label(header, bg="white", fg="#234861", font=("Segoe UI", -14, "bold"),
                             wraplength=222, anchor="w", justify="left")
            label.pack(side="left")
            self.labels[key] = label
            self.controls[key] = ExamControls(group, self, key)
            self.controls[key].pack(fill="x")
            # Для совместимости с загрузчиком профиля. Выбором управляет ExamControls.
            base = ttk.Combobox(group, state="readonly", width=16, textvariable=getattr(a, key + "_choice"))
            base.bind("<<ComboboxSelected>>", lambda e, k=key: self._select(k))
            base.bind("<MouseWheel>", lambda e: "break")
            a._base_rows_by_section[key] = base
            setattr(a, "cmb_" + key, base)
            frame = tk.Frame(group, bg="white")
            frame.pack(fill="x")
            frame.columnconfigure((0, 1), weight=1, uniform="module")
            setattr(a, "frm_" + key + "_modules", frame)
        self.empty = tk.Label(self.inner, text="Нет совпадений", fg="#486678", bg="white")
        self.query.trace_add("write", self._filter)

    def _select(self, key):
        getattr(self.app, "on_" + key + "_select")()
        self.workspace.reflow()

    def _reset(self, key):
        self.app.reset_protocol_section_defaults(key)
        self.workspace.reflow()

    def _wheel(self, event):
        if str(event.widget).startswith(str(self.port) + ".") and self.canvas.yview() != (0.0, 1.0):
            self.canvas.yview_scroll(-2 if event.delta > 0 else 2, "units")

    def search(self):
        if self.input.winfo_manager():
            self.input.pack_forget()
            self.query.set("")
            self.search_btn.configure(text="Поиск")
        else:
            self.input.pack(fill="x", before=self.port, padx=10, pady=4)
            self.search_btn.configure(text="Скрыть")
            self.input.focus_set()

    def _filter(self, *_):
        self.layout()
        self.canvas.yview_moveto(0)

    def show_groups(self, titles):
        self.visible = titles
        state = "normal" if titles else "disabled"
        self.builder_btn.configure(state=state)
        self.classifications_btn.configure(state=state)
        for key, title in titles.items():
            short = "ДПК" if title.lower() == "двенадцатиперстная кишка" else title
            self.labels[key].configure(text=short)
        self.show_bases()

    def show_bases(self) -> None:
        for section in self.visible:
            self.controls[section].refresh()

    def choose_variant(self, section: str, name: str) -> None:
        self._change_exam(section, "__incomplete__", {}, choice=name)

    def change_parameter(self, section: str, name: str, values: dict) -> bool:
        return self._change_exam(section, name, values)

    def change_classification(self, section: str, name: str, values: dict) -> bool:
        return self._change_exam(section, name, values, state_key="__classifications__",
                                 forms_attr="classifications")

    def _change_exam(self, section, name, values, choice=None,
                     state_key="__exam__", forms_attr="exam_parameters"):
        a = self.app
        var = a._section_choice_var(section)
        old_choice = var.get()
        params = a.module_params[section]
        previous = params.get(state_key, {})
        exam = dict(previous)
        if values:
            exam[name] = json.dumps(values, ensure_ascii=False)
        else:
            exam.pop(name, None)
        if exam == previous and (choice is None or old_choice == choice):
            return True
        if a.protocol_is_section_manual_override(section) or a.insert_modules_applied.get(section):
            if not messagebox.askyesno(
                    "Изменить описание?", "Ручной текст и вставки этого отдела будут заменены. Продолжить?",
                    parent=a, default="no"):
                return False
        if choice is not None:
            var.set(choice)
        if exam:
            params[state_key] = exam
        else:
            params.pop(state_key, None)
        try:
            a.protocol_build_section_text(section)
            a.protocol_build_section_text(section, selected_modules=[])
        except ValueError as exc:
            var.set(old_choice)
            if previous:
                params[state_key] = previous
            else:
                params.pop(state_key, None)
            title = "Классификации" if state_key == "__classifications__" else "Параметры исследования"
            messagebox.showerror(title, str(exc), parent=a)
            return False
        self._select(section)
        self.workspace.drafts.changed()
        return True

    def render(self, section, rows):
        a = self.app
        host = getattr(a, "frm_" + section + "_modules")
        self.rows[section] = []
        flags = a.modules_vars[section]
        valid = {row.name for row in rows if not row.is_insert}
        for stale in set(flags) - valid:
            del flags[stale]
        a.selected_modules[section] = [n for n in a.selected_modules.get(section, []) if n in valid]
        if not rows:
            a.insert_modules_applied[section] = []
        for state in rows:
            name = state.name
            row = tk.Frame(host, bg="white")
            label = state.label or name
            if name == "АГПОД":
                label = "Грыжа (АГПОД)"
            finding_form = None
            if state.is_insert:
                action = lambda s=section, n=name: a.on_insert_module_clicked(s, n)
            else:
                if name not in flags:
                    flags[name] = tk.BooleanVar(a, value=state.selected)
                elif state.selected:
                    flags[name].set(True)
                action = lambda s=section, n=name: self._toggle(s, n)
                definitions = getattr(a, section + "_modules", {}) or {}
                module = definitions.get(name)
                finding_form = module.form if isinstance(module, FindingModule) else None
                if finding_form is not None:
                    action = lambda s=section, n=name, f=finding_form: self.open_instances(s, n, f)
            if state.needs_cm and finding_form is None:
                action = lambda s=section, n=name, insert=state.is_insert: self.open_form(s, n, insert)
            button = tk.Button(row, font=self.font, anchor="w", justify="left", bd=0, cursor="hand2",
                               command=action, padx=6, pady=1, relief="flat", highlightthickness=0,
                               activebackground="#ccece6", activeforeground="#07574f")
            button.pack(fill="x")
            self.rows[section].append((state, label, row, button))
            if not state.needs_cm:
                continue
            values = dict(state.param_values or ())
            variables, traces = {}, {}
            for key in state.param_keys or ("cm",):
                var = tk.StringVar(a, value=str(values.get(key, "") or ""))

                variables[key] = var
                def changed(*_, s=section, n=name, p=key, v=var):
                    if self.filling:
                        return
                    a._on_module_param_changed(s, n, p, v, None)
                    self.workspace.schedule_paint()

                traces[key] = var.trace_add("write", changed)
            a.module_param_vars[section][name] = variables
            a._module_param_traces[section][name] = traces

    def open_form(self, section, name, insert=False):
        from endohelper.ui.finding_form import FindingForm

        return FindingForm(self, section, name, insert)

    def open_parameter_builder(self, parent=None):
        return self.open_builder(parent=parent, parameters=True)

    def open_classification_builder(self, parent=None):
        return self.open_builder(parent=parent, classifications=True)

    def _forms_and_save(self, parameters: bool, title: str = "Конструктор находок",
                        classifications: bool = False):
        a = self.app
        base, profile_id = a._resolve_texts_dir(), a.profile_var.get()
        try:
            if classifications:
                load, save = load_classifications, save_classifications
            elif parameters:
                load, save = load_parameters, save_parameters
            else:
                load, save = load_forms, save_forms
            if not parameters and not classifications and profile_id == "colonoscopy":
                reserved = {s: reserved_module_names(getattr(a, s + "_modules")) for s in self.visible}
                load = partial(load_forms, reserved=reserved)
            forms = load(base, profile_id)
        except (OSError, ValueError) as exc:
            messagebox.showerror(title, str(exc), parent=a)
            return None

        def on_save(new_forms: dict) -> None:
            if profile_id != a.profile_var.get() or base != a._resolve_texts_dir():
                raise ValueError("Активный профиль изменился. Откройте конструктор заново.")
            if load(base, profile_id) != forms:
                raise ValueError("Формы изменились на диске. Откройте конструктор заново.")
            if classifications:
                for section in self.visible:
                    for name in a.module_params[section].get("__classifications__", {}):
                        current = getattr(a, "classifications", {}).get(section, {}).get(name)
                        if current != new_forms.get(section, {}).get(name):
                            raise ValueError(f"Сначала отключите классификацию «{name}» в протоколе.")
                save(base, profile_id, new_forms)
                a.classifications = new_forms
                self.workspace.reflow()
                return
            if parameters:
                for section in self.visible:
                    for name in a.module_params[section].get("__exam__", {}):
                        if name == "__incomplete__":
                            continue
                        current = a.exam_parameters.get(section, {}).get(name)
                        if current != new_forms.get(section, {}).get(name):
                            raise ValueError(f"Сначала отключите параметр «{name}» в протоколе.")
                save_parameters(base, profile_id, new_forms)
                a.exam_parameters = new_forms
                self.workspace.reflow()
                return
            for section in self.visible:
                definitions = getattr(a, section + "_modules")
                for name in a._selected_modules_list(section):
                    md = definitions.get(name)
                    if isinstance(md, FindingModule) and new_forms.get(section, {}).get(name) != md.form:
                        raise ValueError(f"В протоколе есть «{name}». Создайте копию формы "
                                         "или сначала уберите её экземпляры из протокола.")
            save_forms(base, profile_id, new_forms)
            rebuild_finding_modules(a, new_forms)
            a._clear_section_cache()
            a._render_all_modules()
            self.workspace.reflow()

        return forms, on_save

    def open_builder(self, parent=None, parameters=False, classifications=False):
        from endohelper.ui.finding_builder import FindingBuilder

        a = self.app
        title = "Конструктор классификаций" if classifications else "Конструктор находок"
        loaded = self._forms_and_save(parameters, title, classifications=classifications)
        if loaded is None:
            return None
        forms, on_save = loaded
        reserved = {} if (parameters or classifications) else {
            s: reserved_module_names(getattr(a, s + "_modules")) for s in self.visible}
        previous = a.grab_current()
        win = FindingBuilder(parent or a, self.visible, forms, reserved, on_save,
                             parameters=parameters or classifications,
                             classifications=classifications)
        if previous is not None:
            def restore_grab(event):
                if event.widget is win and previous.winfo_exists():
                    previous.grab_set()
            win.bind("<Destroy>", restore_grab, add="+")
        return win

    def open_inline(self, section: str, kind: str, selected: str) -> Optional[tk.Toplevel]:
        from endohelper.ui.inline_dialog import open_inline_dialog

        a = self.app
        parameters = kind != "finding"
        loaded = self._forms_and_save(parameters, "Действие с текстом")
        if loaded is None:
            return None
        forms, on_save = loaded

        def commit(name: str, form: dict) -> None:
            key = name.strip() if isinstance(name, str) else ""
            if not key or key.startswith("__"):
                raise ValueError("Укажите название, не начинающееся с __.")
            taken = {str(n).casefold() for n in getattr(a, section + "_modules", {}) or {}}
            taken.update(str(n).casefold() for n in forms.get(section, {}) or {})
            taken.update(str(n).casefold() for n in (a.exam_parameters or {}).get(section, {}) or {})
            taken.update(str(n).casefold() for n in (getattr(a, "classifications", {}) or {}).get(section, {}) or {})
            if key.casefold() in taken:
                raise ValueError(f"Название «{key}» уже используется в этом отделе.")
            if kind in ("replace", "number"):
                from endohelper.core.inline_forms import validate_target

                for text in (a._resolve_main_text(section, []), a.protocol_get_section_text(section),
                             a.protocol_build_section_text(section, selected_modules=[])):
                    validate_target(text, selected, numeric=kind == "number")
            new_forms = {s: dict(items) for s, items in forms.items()}
            new_forms.setdefault(section, {})[key] = form
            on_save(new_forms)

        return open_inline_dialog(self.app, kind, selected, commit)

    def open_instances(self, section: str, name: str, form: dict, initial_index: int = 0):
        from endohelper.ui.finding_instances import FindingInstances

        a = self.app
        params = a.module_params.setdefault(section, {})
        rows = decode_rows(params.get(name, {}))

        def on_apply(new_rows: list) -> bool:
            old_text = a.protocol_get_section_auto_suffix(section)
            if rows and form.get("omit_norm") and a.protocol_is_section_manual_override(section):
                old_text, _ = render_rows(form, params[name])
            if (old_text and old_text not in a.protocol_get_section_text(section)
                    and new_rows != rows and not messagebox.askyesno(
                        "Ручная правка",
                        "Текст находок изменён вручную. Сохранить его и добавить новые "
                        "формулировки отдельно? После этого сверьте описание и заключение.",
                        parent=a, default="no")):
                return False
            if new_rows:
                params[name] = {"__rows": encode_rows(new_rows)}
            else:
                params.pop(name, None)
            a.modules_vars[section][name].set(bool(new_rows))
            a.on_modules_changed(section)
            self.workspace.drafts.changed()
            self.workspace.reflow()
            return True

        return FindingInstances(a, name, form, rows, on_apply, initial_index=initial_index)

    def can_toggle(self, section: str, name: str, enabled: bool) -> bool:
        a = self.app
        if not a.module_params[section].get("__exam__"):
            return True
        names = [n for n in a._selected_modules_list(section) if n != name]
        if enabled:
            names.append(name)
        try:
            a.protocol_build_section_text(section, selected_modules=names)
        except ValueError as exc:
            messagebox.showerror("Параметры исследования", str(exc), parent=a)
            return False
        return True

    def _toggle(self, section, name):
        var = self.app.modules_vars[section][name]
        enabled = not var.get()
        if not self.can_toggle(section, name, enabled):
            return
        var.set(enabled)
        self.app.on_modules_changed(section)
        self.workspace.drafts.changed()
        self.workspace.reflow()

    def layout(self):
        self.show_bases()
        query = self.query.get().strip().casefold()
        for group in self.groups.values():
            group.pack_forget()
        self.empty.pack_forget()
        count = shown = 0
        for key, title in self.visible.items():
            i = 0
            for state, label, row, btn in self.rows[key]:
                if not row.winfo_exists():
                    continue
                var = self.app.modules_vars.get(key, {}).get(state.name)
                checked = bool(var is not None and var.get())
                count += int(checked)
                if query and query not in (title + " " + label).casefold():
                    row.grid_remove()
                    continue
                shown += 1
                custom = isinstance(getattr(self.app, key + "_modules").get(state.name), FindingModule)
                wide = self.font.measure(label) > 89 or (checked and (state.needs_cm or custom))
                if wide and i % 2:
                    i += 1
                row.grid(row=i // 2, column=i % 2, columnspan=2 if wide else 1, padx=2, pady=1, sticky="ew")
                i += 2 if wide else 1
                prefix = "＋ " if state.is_insert else ("✓  " if checked else "□  ")
                suffix = "…" if state.needs_cm else ""
                if checked and state.needs_cm:
                    size = self.app.module_params.get(key, {}).get(state.name, {}).get("cm")
                    if size:
                        suffix = " · " + size + " см"
                if custom:
                    params = self.app.module_params.get(key, {}).get(state.name, {})
                    suffix = " · {} экз.".format(len(decode_rows(params))) if checked else "…"
                btn.configure(text=prefix + label + suffix, wraplength=231 if wide else 111,
                              bg="#d7f2eb" if checked else "#eff4f7",
                              fg="#07685e" if checked else "#203e55")
            host = getattr(self.app, "frm_" + key + "_modules")
            if i:
                host.pack(fill="x")
            else:
                host.pack_forget()
            if i or not query:
                self.groups[key].pack(fill="x", padx=8)
        self.count.configure(text=str(count))
        if query and not shown:
            self.empty.pack(pady=10)

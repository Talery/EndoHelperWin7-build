"""Редактирование параметров без изменения шаблона на диске."""
import tkinter as tk
from tkinter import ttk

from endohelper.core.protocol_modules import _apply_params_to_text
from endohelper.core.smart_protocol import structured, numeric_cm, erosion_text
from endohelper.ui.compact_dialogs import button, NAVY, WHITE, TEAL, BACK
from endohelper.ui.size_presets import is_size_cm_field, preset_row


class FindingForm(tk.Toplevel):
    def __init__(self, panel, section, name, insert=False):
        a = panel.app
        super().__init__(a)
        self.panel, self.section, self.name = panel, section, name
        self.insert_mode = insert
        self.definition = getattr(a, section + "_modules")[name]
        self.special = a.profile_var.get() == "gastroscopy" and structured(section, name, self.definition)
        self.title("Параметры находки")
        self.transient(a)
        self.configure(bg=BACK)
        self.resizable(False, False)
        self.fields = {}
        bar = tk.Frame(self, bg=NAVY, padx=14, pady=10)
        bar.pack(fill="x")
        tk.Label(bar, text=panel.labels[section].cget("text") + "   /   " + name,
                 wraplength=480, font=("Segoe UI", -16, "bold"), bg=NAVY, fg=WHITE).pack(anchor="w")
        body = tk.Frame(self, bg=WHITE, padx=14, pady=10)
        body.pack(fill="both", expand=True, padx=10, pady=(10, 0))
        body.columnconfigure(1, weight=1)
        saved = a.module_params.get(section, {}).get(name, {})
        values = panel.app.module_param_vars[section][name]

        def field(key, title, options=()):
            i = len(self.fields)
            grid_row = i * 2
            var = tk.StringVar(self, value=values[key].get() if key in values else saved.get(key, ""))
            self.fields[key] = var
            tk.Label(body, text=title, font=("Segoe UI", -14), bg=WHITE, fg=NAVY).grid(
                row=grid_row, column=0, sticky="w", padx=(0, 12), pady=4)
            if options:
                widget = ttk.Combobox(body, textvariable=var, values=options, state="readonly", width=32)
            else:
                widget = ttk.Entry(body, textvariable=var, width=32)
            widget.configure(font=("Segoe UI", -15))
            widget.grid(row=grid_row, column=1, sticky="ew", pady=4)
            if is_size_cm_field(key, title, "choice" if options else "number"):
                preset_row(body, var, WHITE).grid(row=grid_row + 1, column=1, sticky="w", pady=(0, 4))
            if not i:
                self.first = widget

        if self.special:
            sites = (["В антральном отделе желудка", "В теле желудка", "В дне желудка",
                      "В теле и антральном отделе желудка", "В желудке"] if section == "stomach" else
                     ["В луковице ДПК", "В нисходящей части ДПК", "В ДПК"])
            field("site", "Локализация", sites)
            field("count", "Количество", ["Одна", "Единичные", "Множественные"])
            field("cm", "Размер до, см")
            field("shape", "Форма", ["", "округлой формы", "овальной формы", "линейной формы", "неправильной формы"])
            field("bed", "Дно", ["", "с чистым дном", "с фибрином на дне"])
        else:
            for key in values:
                caption = {"cm": "Размер, см", "txt": "Текст"}.get(key, "Параметр " + key)
                if name == "АГПОД" and key == "cm":
                    caption = "Расстояние, см"
                field(key, caption)
        tk.Label(self, text="Что попадёт в описание", font=("Segoe UI", -13, "bold"), bg=BACK,
                 fg=NAVY).pack(anchor="w", padx=14, pady=(10, 4))
        self.preview = tk.Text(self, font=("Segoe UI", -15), bg=WHITE, fg=NAVY, bd=0, wrap="word",
                               width=55, height=5, padx=8, pady=6)
        self.preview.pack(fill="x", padx=10)
        self.warning = tk.Label(self, fg="#993a19", bg=BACK, anchor="w", font=("Segoe UI", -13))
        self.warning.pack(fill="x", padx=12, pady=3)
        actions = tk.Frame(self, bg=BACK)
        actions.pack(fill="x", padx=10, pady=(0, 10))
        self.apply = button(actions, "Вставить" if insert else "Применить", self.accept, True)
        self.apply.pack(side="right")
        button(actions, "Отмена", self.destroy).pack(side="right", padx=6)
        if not insert and a.modules_vars[section][name].get():
            button(actions, "Убрать находку", self.remove).pack(side="left")
        for var in self.fields.values():
            var.trace_add("write", self.update_preview)
        self.update_preview()
        self.bind("<Escape>", lambda e: self.destroy())
        self.bind("<Return>", lambda e: self.apply.invoke())
        self.update_idletasks()
        self.geometry("+%d+%d" % (max(0, (self.winfo_screenwidth() - self.winfo_reqwidth()) // 2),
                                  max(0, (self.winfo_screenheight() - self.winfo_reqheight() - 60) // 2)))
        self.grab_set()
        self.first.focus_set()

    def update_preview(self, *_):
        values = {k: v.get().strip() for k, v in self.fields.items()}
        error = ""
        if self.special:
            if not values["site"] or not values["count"]:
                error = "Выберите локализацию и количество."
            elif not numeric_cm(values["cm"]):
                error = "Введите положительный размер в сантиметрах, например 0,4."
            else:
                values["cm"] = numeric_cm(values["cm"])
            preview = erosion_text(values) if not error else ""
        else:
            if any(not v for v in values.values()):
                error = "Заполните параметры находки."
            preview = "\n".join(_apply_params_to_text(str(p.get("value", "")), values)
                                for p in self.definition.patches)
        self.values = values
        self.preview.configure(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", preview)
        self.preview.configure(state="disabled")
        self.warning.configure(text=error)
        self.apply.configure(state="disabled" if error else "normal")

    def accept(self):
        a, key, name = self.panel.app, self.section, self.name
        if self.apply["state"] == "disabled":
            return
        old = a.module_params[key].get(name)
        if not self.insert_mode and a.module_params[key].get("__exam__"):
            a.module_params[key][name] = self.values
            allowed = self.panel.can_toggle(key, name, True)
            if old is None:
                a.module_params[key].pop(name)
            else:
                a.module_params[key][name] = old
            if not allowed:
                return
        self.panel.filling = True
        try:
            for k, var in a.module_param_vars[key][name].items():
                var.set(self.values[k])
            a.module_params.setdefault(key, {})[name] = dict(self.values)
        finally:
            self.panel.filling = False
        self.destroy()
        if self.insert_mode:
            a.on_insert_module_clicked(key, name)
        else:
            a.modules_vars[key][name].set(True)
            a.on_modules_changed(key)
        self.panel.workspace.drafts.changed()
        self.panel.workspace.reflow()

    def remove(self):
        self.destroy()
        self.panel._toggle(self.section, self.name)

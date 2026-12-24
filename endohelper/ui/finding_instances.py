import tkinter as tk
from tkinter import ttk

from endohelper.core.finding_forms import LA_EXTENTS, LEGACY_LA_EXTENTS, render_row
from endohelper.ui.compact_dialogs import BACK, NAVY, WHITE, button
from endohelper.ui.size_presets import is_size_cm_field, preset_row


class FindingInstances(tk.Toplevel):
    """Модальное окно редактирования экземпляров находки."""

    def __init__(self, parent, name: str, form: dict, rows: list, on_apply,
                 initial_index: int = 0) -> None:
        super().__init__(parent)
        self.title("Экземпляры: {}".format(name))
        long_preview = "NORM_JUNCTION" in form.get("omit_norm", ()) or form.get("grading")
        height = 630 if form.get("grading") or len(form["fields"]) >= 7 else 540 if long_preview else 500
        height = min(height, max(420, self.winfo_screenheight() - 90))
        self.geometry("770x%d+%d+%d" % (height, max(0, (self.winfo_screenwidth() - 770) // 2),
                                       max(0, (self.winfo_screenheight() - height - 40) // 2)))
        self.minsize(700, 420)
        self.configure(bg=BACK)
        tk.Label(self, text=name, font=("Segoe UI", -16, "bold"), anchor="w",
                 bg=NAVY, fg=WHITE, padx=12, pady=7).pack(fill="x")
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Escape>", lambda _e: self.destroy())

        self.form = form
        self.on_apply = on_apply
        self.rows = [dict(r) for r in rows] or [{}]
        self.index = initial_index
        self.variables = {}
        self.loading = False

        foot = tk.Frame(self, bg=WHITE, padx=12, pady=6)
        foot.pack(side="bottom", fill="x")
        button(foot, "Применить", self._apply, True).pack(side="right")
        button(foot, "Отмена", self.destroy).pack(side="right", padx=(0, 8))

        body = ttk.Frame(self, padding=12)
        body.pack(fill="both", expand=True)
        body.rowconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)

        left = ttk.Frame(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        ttk.Label(left, text="Экземпляры", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 4))
        lst = ttk.Frame(left)
        lst.pack(fill="both", expand=True)
        self.items = tk.Listbox(lst, width=26, exportselection=False, activestyle="none",
                                font=("Segoe UI", 10), borderwidth=1, highlightthickness=0)
        self.items.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(lst, orient="vertical", command=self.items.yview)
        sb.pack(side="right", fill="y")
        self.items.configure(yscrollcommand=sb.set)
        self.items.bind("<<ListboxSelect>>", self._select)

        bar = ttk.Frame(left)
        bar.pack(fill="x", pady=(8, 0))
        button(bar, "+ Ещё", self._add, True).pack(side="left")
        button(bar, "Удалить", self._delete).pack(side="left", padx=(6, 0))

        right = ttk.Frame(body)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)

        wrap = ttk.Frame(right)
        wrap.grid(row=0, column=0, sticky="nsew")
        wrap.rowconfigure(0, weight=1)
        wrap.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(wrap, bg="#ffffff", highlightthickness=1,
                                highlightbackground="#d0d4da", height=220)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=vsb.set)
        self.fields_frame = ttk.Frame(self.canvas, padding=10)
        self._fields_window = self.canvas.create_window((0, 0), window=self.fields_frame, anchor="nw")
        self.fields_frame.bind("<Configure>",
                               lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>",
                         lambda e: self.canvas.itemconfigure(self._fields_window, width=e.width))

        ttk.Label(right, text="Предпросмотр", font=("Segoe UI", 10, "bold")).grid(
            row=1, column=0, sticky="w", pady=(10, 2))
        self.preview = tk.Text(right, wrap="word", height=9 if form.get("grading") == "kimura" else 6 if long_preview else 4,
                               width=1, bg=WHITE,
                               fg=NAVY, font=("Segoe UI", -13), relief="flat", padx=6, pady=4)
        self.preview.grid(row=2, column=0, sticky="ew")
        self.warning = ttk.Label(right, text="", foreground="#b00020", wraplength=440, justify="left")
        self.warning.grid(row=3, column=0, sticky="ew", pady=(4, 0))

        self._fields(self.fields_frame)
        self._load()
        self.grab_set()
        if form.get("grading") and form["fields"][0]["key"] == "mm":
            self.size_entry.focus_set()
            self.size_entry.selection_range(0, "end")
            self.size_entry.bind("<Return>", lambda _event: self._apply())

    def _fields(self, parent: tk.Widget) -> None:
        """Отрисовывает поля формы и связывает их с переменными."""
        for field in self.form["fields"]:
            row = ttk.Frame(parent)
            row.pack(fill="x", pady=2)
            label = field["label"]
            if field.get("required"):
                label += " *"
            kind = field["type"]
            var = tk.StringVar(self)
            self.variables[field["key"]] = var
            if kind == "check":
                ttk.Checkbutton(
                    row, text=label, variable=var,
                    onvalue="1", offvalue="").pack(anchor="w")
            else:
                ttk.Label(row, text=label).pack(anchor="w")
                la_options = (
                    self.form.get("grading") == "la" and field["key"] == "extent"
                    and all(o in LA_EXTENTS or o in LEGACY_LA_EXTENTS
                            for o in field.get("options", []))
                )
                if la_options:
                    captions = ("Без перехода между вершинами соседних складок",
                                "Есть переход, менее 75% окружности пищевода",
                                "75% окружности пищевода или более")
                    for option in field["options"]:
                        variants = LA_EXTENTS if option in LA_EXTENTS else LEGACY_LA_EXTENTS
                        ttk.Radiobutton(row, text=captions[variants.index(option)],
                                        variable=var, value=option).pack(anchor="w")
                elif kind == "choice":
                    ttk.Combobox(
                        row, textvariable=var, state="readonly",
                        values=[""] + list(field["options"])).pack(fill="x")
                else:
                    entry = ttk.Entry(row, textvariable=var)
                    entry.pack(fill="x")
                    if field["key"] == "mm":
                        self.size_entry = entry
                    if ("NORM_JUNCTION" not in self.form.get("omit_norm", ())
                            and is_size_cm_field(field["key"], field["label"], kind)):
                        preset_row(row, var).pack(anchor="w", pady=(2, 0))
            var.trace_add("write", self._changed)

    def _changed(self, *_: object) -> None:
        """Обновляет текущую строку и живой предпросмотр при вводе."""
        if self.loading or self.index < 0:
            return
        values = {key: var.get() for key, var in self.variables.items()}
        self.rows[self.index] = values
        self.items.delete(self.index)
        self.items.insert(self.index, self._caption(self.index))
        self.items.selection_set(self.index)
        try:
            description, conclusion = render_row(self.form, values)
        except ValueError as exc:
            self._preview("")
            self.warning.config(text=str(exc))
            return
        self.warning.config(text="")
        self._preview((description + ("\nЗаключение — " + conclusion if conclusion else "")))

    def _preview(self, text: str) -> None:
        self.preview.configure(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", text)
        self.preview.configure(state="disabled")

    def _caption(self, index: int) -> str:
        row = self.rows[index]
        values = [row.get(f["key"], "") for f in self.form["fields"] if f["type"] != "check"]
        summary = " · ".join(filter(None, values))
        return f"{index + 1}. {summary or 'Находка'}"

    def _load(self):
        self.loading = True
        self.items.delete(0, tk.END)
        for i in range(len(self.rows)):
            self.items.insert(tk.END, self._caption(i))
        if not self.rows:
            self.index = -1
        elif self.index < 0 or self.index >= len(self.rows):
            self.index = 0
        if self.index >= 0:
            self.items.selection_set(self.index)
            self.items.see(self.index)
        row = self.rows[self.index] if self.index >= 0 else {}
        for field in self.form.get("fields", []):
            key = field["key"]
            var = self.variables.get(key)
            if var is not None:
                default = ""
                if self.form.get("grading") == "la" and key == "extent":
                    options = field.get("options", [])
                    if LA_EXTENTS[0] in options:
                        default = LA_EXTENTS[0]
                    elif LEGACY_LA_EXTENTS[0] in options:
                        default = LEGACY_LA_EXTENTS[0]
                    elif options:
                        default = options[0]
                var.set(str(row.get(key, default)))
        self.loading = False
        if self.index < 0:
            self.canvas.itemconfigure(self._fields_window, state="hidden")
            self._preview("Список пуст. Нажмите «Применить», чтобы убрать находку из протокола.")
            self.warning.config(text="")
        else:
            self.canvas.itemconfigure(self._fields_window, state="normal")
            self.canvas.yview_moveto(0)
            self._changed()

    def _select(self, event=None):
        if self.loading:
            return
        selected = self.items.curselection()
        if not selected:
            return
        index = selected[0]
        if index == self.index:
            return
        self.index = index
        self._load()

    def _add(self):
        self.rows.append({})
        self.index = len(self.rows) - 1
        self._load()

    def _delete(self):
        if self.index < 0 or self.index >= len(self.rows):
            return
        del self.rows[self.index]
        if not self.rows:
            self.index = -1
        else:
            self.index = min(self.index, len(self.rows) - 1)
        self._load()

    def _apply(self):
        for index, row in enumerate(self.rows):
            try:
                render_row(self.form, row)
            except ValueError as exc:
                self.index = index
                self._load()
                self.warning.config(
                    text="Экземпляр %d: %s" % (index + 1, exc)
                )
                return
        try:
            if self.on_apply(self.rows) is False:
                return
        except ValueError as exc:
            self.warning.config(text=str(exc))
            return
        self.destroy()

import tkinter as tk
from tkinter import ttk
from typing import Callable

from endohelper.core.exam_parameters import render_parameter
from endohelper.ui.compact_dialogs import button, NAVY, WHITE, BACK
from endohelper.ui.size_presets import is_size_cm_field, preset_row


def edit_details(parent: tk.Tk, name: str, form: dict, values: dict, on_apply: Callable[[dict], None]) -> tk.Toplevel:
    win = tk.Toplevel(parent)
    win.configure(bg=BACK)
    win.transient(parent)
    fields = form["fields"]
    vals = dict(values)
    first = fields[0]
    value = vals.get(first["key"], "")
    title = name if first["type"] == "check" else f"{name} — {value}"
    win.title(title)
    height = min(550, 210 + 42 * len(fields))
    win.geometry("550x%d+%d+%d" % (height, max(0, (win.winfo_screenwidth() - 550) // 2),
                                    max(0, (win.winfo_screenheight() - height - 50) // 2)))
    tk.Label(win, text=title, bg=NAVY, fg=WHITE, font=("Segoe UI", -15, "bold"),
             anchor="w", padx=12, pady=7).pack(fill="x")
    bar = tk.Frame(win, bg=BACK)
    bar.pack(side="bottom", fill="x", padx=10, pady=10)
    top = tk.Frame(win, bg=BACK)
    top.pack(fill="x", padx=10, pady=(10, 4))
    preview = tk.StringVar(win)
    tk.Label(top, textvariable=preview, bg=BACK, fg=NAVY, anchor="w", justify="left", wraplength=510, height=4).pack(fill="x")
    mid = tk.Frame(win, bg=BACK)
    mid.pack(fill="both", expand=True, padx=10, pady=4)
    canvas = tk.Canvas(mid, bg=WHITE, highlightthickness=0)
    sb = tk.Scrollbar(mid, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=sb.set)
    canvas.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    inner = tk.Frame(canvas, bg=WHITE)
    wid = canvas.create_window((0, 0), window=inner, anchor="nw")
    inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda e: canvas.itemconfigure(wid, width=e.width))

    def update(*_) -> None:
        try:
            d, c = render_parameter(form, vals, preview=True)
            preview.set(f"{d}\n{c}")
        except ValueError as e:
            preview.set(str(e))

    for f in fields[1:]:
        k = f["key"]
        label = f["label"] + (" *" if f.get("required") else "")
        typ = str(f.get("type", "text"))
        init = vals.get(k, "")
        var = tk.StringVar(win, value=("1" if init == "1" else "") if typ == "check" else init)
        vals[k] = var.get()
        row = tk.Frame(inner, bg=WHITE)
        row.pack(fill="x", padx=8, pady=4)
        tk.Label(row, text=label, bg=WHITE, fg=NAVY, width=26, anchor="w", justify="left").pack(side="left")
        if typ == "check":
            tk.Checkbutton(row, variable=var, onvalue="1", offvalue="", bg=WHITE, activebackground=WHITE).pack(side="left")
        elif typ == "choice":
            ttk.Combobox(row, textvariable=var, values=[""] + f["options"],
                         state="readonly").pack(side="left", fill="x", expand=True)
        elif is_size_cm_field(k, str(f.get("label", "")), typ):
            box = tk.Frame(row, bg=WHITE)
            box.pack(side="left", fill="x", expand=True)
            tk.Entry(box, textvariable=var).pack(fill="x")
            preset_row(box, var, WHITE).pack(anchor="w", pady=(2, 0))
        else:
            tk.Entry(row, textvariable=var).pack(side="left", fill="x", expand=True)
        def changed(*_, key=k, v=var):
            vals[key] = v.get()
            update()
        var.trace_add("write", changed)
    update()

    def apply() -> None:
        try:
            render_parameter(form, vals)
        except ValueError as exc:
            preview.set(str(exc))
            return
        if on_apply(dict(vals)) is not False:
            win.destroy()

    button(bar, "Отмена", win.destroy).pack(side="right", padx=4)
    button(bar, "Применить", apply, primary=True).pack(side="right")
    win.bind("<Escape>", lambda _e: win.destroy())
    win.grab_set()
    return win

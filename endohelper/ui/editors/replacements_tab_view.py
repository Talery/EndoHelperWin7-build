from tkinter import ttk
from typing import Mapping


def build_replacements_tab_ui(tab, *, ui: Mapping[str, str], category_titles: Mapping[str, str]) -> None:
    root = tab.frame

    header = ttk.Frame(root)
    header.pack(fill="x", padx=10, pady=10)

    ttk.Button(header, text=ui["reload"], command=tab.load_file).pack(side="left")

    file_name = tab._file_name()
    ttk.Label(header, text=f"{ui['file']}: {file_name}", foreground="#666").pack(side="right")

    info = ttk.Label(root, text=ui["info"], foreground="#555")
    info.pack(fill="x", padx=10, pady=(0, 8))

    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    device_title = category_titles["device"]
    doctor_title = category_titles["doctor"]
    nurse_title = category_titles["nurse"]

    tab.tab_device = tab._make_tab(notebook, device_title)
    tab.tab_doctor = tab._make_tab(notebook, doctor_title)
    tab.tab_nurse = tab._make_tab(notebook, nurse_title)

    notebook.add(tab.tab_device["frame"], text=f"{device_title} (\u2116_\u0430\u043f\u043f\u0430\u0440\u0430\u0442\u0430)")
    notebook.add(tab.tab_doctor["frame"], text=doctor_title)
    notebook.add(tab.tab_nurse["frame"], text=nurse_title)


def make_replacements_tab(tab, notebook: ttk.Notebook, label: str, *, ui: Mapping[str, str]):
    frame = ttk.Frame(notebook)

    table_wrap = ttk.Frame(frame)
    table_wrap.pack(fill="both", expand=True, padx=8, pady=(8, 6))

    tree = ttk.Treeview(table_wrap, columns=("from", "to"), show="headings", selectmode="extended")
    if getattr(tab.owner, "_compact_dialog", False):
        tree.configure(style="EH.Treeview", height=5)
    tree.heading("from", text=ui["if_excel"])
    tree.heading("to", text=ui["word_value"])
    tree.column("from", width=260, anchor="w")
    tree.column("to", width=520, anchor="w")

    ysb = ttk.Scrollbar(table_wrap, orient="vertical", command=tree.yview)
    xsb = ttk.Scrollbar(table_wrap, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)

    tree.grid(row=0, column=0, sticky="nsew")
    ysb.grid(row=0, column=1, sticky="ns")
    xsb.grid(row=1, column=0, sticky="ew")
    table_wrap.rowconfigure(0, weight=1)
    table_wrap.columnconfigure(0, weight=1)

    form = ttk.Frame(frame)
    form.pack(fill="x", padx=8, pady=(0, 10))

    ttk.Label(form, text="Excel:").pack(side="left")
    ent_from = ttk.Entry(form, width=24)
    ent_from.pack(side="left", padx=(6, 10))

    ttk.Label(form, text="-> Word:").pack(side="left")
    ent_to = ttk.Entry(form)
    ent_to.pack(side="left", fill="x", expand=True, padx=(6, 10))

    ttk.Button(
        form,
        text=ui["add_or_update"],
        command=lambda: tab._add_or_update(label, tree, ent_from, ent_to),
    ).pack(side="left")
    ttk.Button(
        form,
        text=ui["delete_selected"],
        command=lambda: tab._delete_selected(label, tree),
    ).pack(side="left", padx=(6, 0))

    ent_from.bind("<Return>", lambda _e: tab._add_or_update(label, tree, ent_from, ent_to))
    ent_to.bind("<Return>", lambda _e: tab._add_or_update(label, tree, ent_from, ent_to))

    def on_double_click(_evt):
        item = tree.focus()
        if not item:
            return
        values = tree.item(item, "values") or ()
        if len(values) != 2:
            return
        ent_from.delete(0, "end")
        ent_from.insert(0, str(values[0]))
        ent_to.delete(0, "end")
        ent_to.insert(0, str(values[1]))
        ent_to.focus_set()

    tree.bind("<Double-1>", on_double_click)
    return {"frame": frame, "tree": tree}

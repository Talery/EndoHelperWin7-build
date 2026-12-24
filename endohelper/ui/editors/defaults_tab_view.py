from tkinter import ttk
from typing import Mapping


def build_defaults_tab_ui(tab, ui: Mapping[str, str]) -> None:
    root = tab.frame

    header = ttk.Frame(root)
    header.pack(fill="x", padx=10, pady=10)

    ttk.Label(header, text=ui["section"]).pack(side="left")
    cmb = ttk.Combobox(
        header,
        textvariable=tab.section_var,
        state="readonly",
        values=[label for label, _section in tab._section_options],
        width=32,
    )
    cmb.pack(side="left", padx=(8, 12))
    cmb.bind("<<ComboboxSelected>>", lambda _e: tab.refresh_table())

    ttk.Button(header, text=ui["reload"], command=tab.load_file).pack(side="left")

    tab.vars_label = ttk.Label(header, text=ui["vars_wait"], foreground="#666")
    tab.vars_label.pack(side="right")

    body = ttk.Frame(root)
    body.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    table_frame = ttk.LabelFrame(body, text=ui["table_title"])
    table_frame.pack(fill="both", expand=True)

    tab.tree = ttk.Treeview(table_frame, columns=("field", "value"), show="headings", selectmode="browse")
    if getattr(tab.owner, "_compact_dialog", False):
        tab.tree.configure(style="EH.Treeview", height=5)
    tab.tree.heading("field", text=ui["col_field"])
    tab.tree.heading("value", text=ui["col_value"])
    tab.tree.column("field", width=220, anchor="w")
    tab.tree.column("value", width=680, anchor="w")
    tab.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)

    vsb = ttk.Scrollbar(table_frame, orient="vertical", command=tab.tree.yview)
    tab.tree.configure(yscrollcommand=vsb.set)
    vsb.pack(side="right", fill="y", padx=(0, 8), pady=8)

    tab.tree.bind("<Double-1>", tab.on_double_click)

    controls = ttk.Frame(body)
    controls.pack(fill="x", pady=(8, 0))

    ttk.Button(controls, text=ui["add"], command=tab.add_row).pack(side="left")
    ttk.Button(controls, text=ui["delete"], command=tab.delete_row).pack(side="left", padx=8)

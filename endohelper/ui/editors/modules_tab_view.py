import tkinter as tk
from tkinter import ttk


def build_modules_tab_ui(tab, *, ui) -> None:
    if getattr(tab.owner, "_compact_dialog", False):
        from endohelper.ui.editors.compact_tabs import modules

        return modules(tab)
    root = tab.frame

    header = ttk.Frame(root)
    header.pack(fill="x", padx=10, pady=10)

    ttk.Label(header, text=ui["section"]).pack(side="left")
    cmb = ttk.Combobox(
        header,
        textvariable=tab.mod_file_var,
        state="readonly",
        values=[label for label, _filename in tab._mod_options],
        width=36,
    )
    cmb.pack(side="left", padx=(8, 12))
    cmb.bind("<<ComboboxSelected>>", lambda _e: tab._on_module_file_selected())

    ttk.Button(header, text=ui["reload"], command=tab.load_file).pack(side="left")

    tab.vars_label = ttk.Label(header, text=ui["vars_wait"], foreground="#666")
    tab.vars_label.pack(side="right")

    body = ttk.Frame(root)
    body.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    left = ttk.LabelFrame(body, text=ui["modules_group"])
    left.pack(side="left", fill="y", padx=(0, 10))

    tab.lst = tk.Listbox(left, height=18, exportselection=False)
    tab.lst.pack(fill="both", expand=True, padx=8, pady=8)
    tab.lst.bind("<<ListboxSelect>>", lambda _e: tab.on_select())

    btns_left = ttk.Frame(left)
    btns_left.pack(fill="x", padx=8, pady=(0, 8))
    ttk.Button(btns_left, text=ui["add_module"], command=tab.add_module).pack(side="left", fill="x", expand=True)
    ttk.Button(btns_left, text=ui["delete_module"], command=tab.delete_module).pack(side="left", padx=8, fill="x", expand=True)
    btns_order = ttk.Frame(left)
    btns_order.pack(fill="x", padx=8, pady=(0, 8))
    ttk.Button(btns_order, text=ui["move_up"], command=tab.move_module_up).pack(side="left", fill="x", expand=True)
    ttk.Button(btns_order, text=ui["move_down"], command=tab.move_module_down).pack(side="left", padx=8, fill="x", expand=True)

    right = ttk.LabelFrame(body, text=ui["edit_group"])
    right.pack(side="left", fill="both", expand=True)

    row_name = ttk.Frame(right)
    row_name.pack(fill="x", padx=10, pady=(10, 6))
    ttk.Label(row_name, text=ui["name"]).grid(row=0, column=0, sticky="w")
    tab.ent_name = ttk.Entry(row_name)
    tab.ent_name.grid(row=0, column=1, sticky="ew", padx=(8, 0))
    row_name.columnconfigure(1, weight=1)

    row_conclusion = ttk.Frame(right)
    row_conclusion.pack(fill="x", padx=10, pady=(0, 10))
    ttk.Label(row_conclusion, text=ui["conclusion"]).grid(row=0, column=0, sticky="w")
    tab.ent_concl = ttk.Entry(row_conclusion)
    tab.ent_concl.grid(row=0, column=1, sticky="ew", padx=(8, 0))
    row_conclusion.columnconfigure(1, weight=1)

    ttk.Separator(right).pack(fill="x", padx=10, pady=6)

    row_op = ttk.Frame(right)
    row_op.pack(fill="x", padx=10, pady=(6, 6))
    ttk.Label(row_op, text=ui["operation"]).grid(row=0, column=0, sticky="w")

    tab.op_var = tk.StringVar(value="append_field")
    ttk.Radiobutton(row_op, text=ui["op_append"], variable=tab.op_var, value="append_field").grid(
        row=0, column=1, sticky="w", padx=(10, 0)
    )
    ttk.Radiobutton(row_op, text=ui["op_set"], variable=tab.op_var, value="set_field").grid(
        row=0, column=2, sticky="w", padx=(10, 0)
    )
    ttk.Radiobutton(row_op, text=ui["op_insert"], variable=tab.op_var, value="insert_text").grid(
        row=0, column=3, sticky="w", padx=(10, 0)
    )

    row_field = ttk.Frame(right)
    row_field.pack(fill="x", padx=10, pady=(0, 6))
    ttk.Label(row_field, text=ui["field"]).grid(row=0, column=0, sticky="w")

    tab.field_var = tk.StringVar(value="")
    tab.cmb_field = ttk.Combobox(row_field, textvariable=tab.field_var, values=[], width=28)
    tab.cmb_field.grid(row=0, column=1, sticky="w", padx=(8, 0))
    ttk.Button(row_field, text="+", width=3, command=tab.add_patch).grid(row=0, column=2, sticky="w", padx=(6, 0))
    ttk.Button(row_field, text="-", width=3, command=tab.delete_patch).grid(row=0, column=3, sticky="w", padx=(4, 0))

    ttk.Label(row_field, text=ui["field_hint"], foreground="#666").grid(
        row=1, column=1, columnspan=3, sticky="w", padx=(8, 0), pady=(4, 0)
    )

    row_patches = ttk.Frame(right)
    row_patches.pack(fill="x", padx=10, pady=(0, 6))
    ttk.Label(row_patches, text=ui["patches"]).pack(anchor="w")
    tab.lst_patches = tk.Listbox(row_patches, height=5, exportselection=False)
    tab.lst_patches.pack(fill="x", pady=(4, 0))
    tab.lst_patches.bind("<<ListboxSelect>>", lambda _e: tab.on_patch_select())

    ttk.Label(right, text=ui["value_text"], foreground="#444").pack(anchor="w", padx=10, pady=(6, 2))
    value_box = ttk.Frame(
        right,
        width=tab.VALUE_TEXT_MIN_WIDTH,
        height=tab.VALUE_TEXT_MIN_HEIGHT,
    )
    value_box.pack(fill="both", expand=True, padx=10, pady=(0, 10))
    value_box.pack_propagate(False)

    tab.txt_value = tk.Text(value_box, height=10, wrap="word", undo=True)
    try:
        from endohelper.ui.app_utils import _bind_text_widget_shortcuts

        _bind_text_widget_shortcuts(tab.txt_value)
    except Exception:
        pass
    tab.txt_value.pack(fill="both", expand=True)

    footer = ttk.Frame(right)
    footer.pack(fill="x", padx=10, pady=(0, 10))
    ttk.Button(footer, text=ui["save_module"], command=tab.save_file).pack(side="right")
    ttk.Button(footer, text=ui["reset_changes"], command=tab.reload_current).pack(side="right", padx=8)

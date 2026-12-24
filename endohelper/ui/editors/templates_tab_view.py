import tkinter as tk
from tkinter import ttk


def build_templates_tab_ui(tab) -> None:
    if getattr(tab.owner, "_compact_dialog", False):
        from endohelper.ui.editors.compact_tabs import templates

        return templates(tab)
    root = tab.frame

    header = ttk.Frame(root)
    header.pack(fill="x", padx=10, pady=10)

    ttk.Label(header, text="Раздел:").pack(side="left")
    cmb = ttk.Combobox(
        header,
        textvariable=tab.tpl_file_var,
        state="readonly",
        values=[label for label, _filename in tab._tpl_options],
        width=36,
    )
    cmb.pack(side="left", padx=(8, 12))
    cmb.bind("<<ComboboxSelected>>", lambda e: tab.load_file())

    ttk.Button(header, text="Перезагрузить", command=tab.load_file).pack(side="left")

    ttk.Label(
        header,
        text="Формат: Название - { ... } (внутри можно [CONTENT], [MUCOSA] и т.д.)",
        foreground="#666",
    ).pack(side="right")

    body = ttk.Frame(root)
    body.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    left = ttk.LabelFrame(body, text="Варианты")
    left.pack(side="left", fill="y", padx=(0, 10))

    tab.lst = tk.Listbox(left, height=18)
    tab.lst.pack(fill="both", expand=True, padx=8, pady=8)
    tab.lst.bind("<<ListboxSelect>>", lambda e: tab.on_select())

    btns_left = ttk.Frame(left)
    btns_left.pack(fill="x", padx=8, pady=(0, 8))
    ttk.Button(btns_left, text="+ Добавить", command=tab.add_variant).pack(side="left", fill="x", expand=True)
    ttk.Button(btns_left, text="− Удалить", command=tab.delete_variant).pack(side="left", padx=8, fill="x", expand=True)

    right = ttk.LabelFrame(body, text="Редактирование")
    right.pack(side="left", fill="both", expand=True)

    frm_name = ttk.Frame(right)
    frm_name.pack(fill="x", padx=10, pady=(10, 6))

    ttk.Label(frm_name, text="Название:").pack(side="left")
    tab.ent_title = ttk.Entry(frm_name)
    tab.ent_title.pack(side="left", fill="x", expand=True, padx=(8, 0))
    ttk.Checkbutton(
        frm_name,
        text="Учитывать в заключении",
        variable=tab.include_in_conclusion_var,
        command=lambda: tab.owner.mark_dirty(tab.TAB_ID),
    ).pack(side="left", padx=(10, 0))
    ttk.Checkbutton(
        frm_name,
        text="База по умолчанию",
        variable=tab.default_base_var,
        command=lambda: tab.owner.mark_dirty(tab.TAB_ID),
    ).pack(side="left", padx=(10, 0))

    ttk.Label(right, text="Описание (текст шаблона):", foreground="#444").pack(anchor="w", padx=10, pady=(6, 2))
    text_box = ttk.Frame(
        right,
        width=tab.BODY_TEXT_MIN_WIDTH,
        height=tab.BODY_TEXT_MIN_HEIGHT,
    )
    text_box.pack(fill="both", expand=True, padx=10, pady=(0, 10))
    text_box.pack_propagate(False)

    tab.txt_body = tk.Text(text_box, height=18, wrap="word", undo=True)
    try:
        from endohelper.ui.app_utils import _bind_text_widget_shortcuts

        _bind_text_widget_shortcuts(tab.txt_body)
    except Exception:
        pass
    tab.txt_body.pack(fill="both", expand=True)

    footer = ttk.Frame(right)
    footer.pack(fill="x", padx=10, pady=(0, 10))
    ttk.Button(footer, text="Сохранить вариант", command=tab.save_current).pack(side="right")
    ttk.Button(footer, text="Сбросить правки", command=tab.reload_current).pack(side="right", padx=8)

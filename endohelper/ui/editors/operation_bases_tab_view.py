import tkinter as tk
from tkinter import ttk


def _build_multiline_field(parent, label: str):
    ttk.Label(parent, text=label).pack(anchor="w", pady=(8, 2))
    box = ttk.Frame(parent)
    box.pack(fill="both", expand=True)
    text = tk.Text(box, height=5, wrap="word", undo=True)
    scroll = ttk.Scrollbar(box, orient="vertical", command=text.yview)
    text.configure(yscrollcommand=scroll.set)
    try:
        from endohelper.ui.app_utils import _bind_text_widget_shortcuts

        _bind_text_widget_shortcuts(text)
    except Exception:
        pass
    text.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    return text


def build_operation_bases_tab_ui(tab) -> None:
    if getattr(tab.owner, "_compact_dialog", False):
        from endohelper.ui.editors.compact_tabs import operation

        return operation(tab)
    root = tab.frame

    body = ttk.Frame(root)
    body.pack(fill="both", expand=True, padx=10, pady=10)

    left = ttk.LabelFrame(body, text="Базы")
    left.pack(side="left", fill="y", padx=(0, 10))

    tab.lst = tk.Listbox(left, height=18, exportselection=False)
    tab.lst.pack(fill="both", expand=True, padx=8, pady=8)
    tab.lst.bind("<<ListboxSelect>>", lambda _e: tab.on_select())

    row = ttk.Frame(left)
    row.pack(fill="x", padx=8, pady=(0, 8))
    ttk.Button(row, text="+ Добавить", command=tab.add_base).pack(side="left", fill="x", expand=True)
    ttk.Button(row, text="- Удалить", command=tab.delete_base).pack(side="left", fill="x", expand=True, padx=(8, 0))

    right = ttk.LabelFrame(body, text="Данные базы")
    right.pack(side="left", fill="both", expand=True)

    form = ttk.Frame(right)
    form.pack(fill="both", expand=True, padx=10, pady=10)

    ttk.Label(form, text="Название базы:").pack(anchor="w")
    tab.ent_title = ttk.Entry(form, textvariable=tab.title_var)
    tab.ent_title.pack(fill="x", pady=(2, 6))

    ttk.Label(form, text="Источник таблицы:").pack(anchor="w")
    tab.cmb_table_source = ttk.Combobox(form, textvariable=tab.table_source_id_var, state="readonly")
    tab.cmb_table_source.pack(fill="x", pady=(2, 6))

    ttk.Label(form, text="Код услуги:").pack(anchor="w")
    tab.ent_service_code = ttk.Entry(form, textvariable=tab.service_code_var)
    tab.ent_service_code.pack(fill="x", pady=(2, 6))

    ttk.Label(form, text="Наименование оперативного вмешательства:").pack(anchor="w")
    tab.ent_operation_name = ttk.Entry(form, textvariable=tab.operation_name_var)
    tab.ent_operation_name.pack(fill="x", pady=(2, 6))

    ttk.Label(form, text="Основное заболевание:").pack(anchor="w")
    tab.ent_main_disease = ttk.Entry(form, textvariable=tab.main_disease_var)
    tab.ent_main_disease.pack(fill="x", pady=(2, 6))

    tab.txt_operation_description = _build_multiline_field(form, "Описание оперативного вмешательства:")
    tab.txt_operation_course = _build_multiline_field(form, "Ход операции:")
    tab.txt_medical_devices = _build_multiline_field(form, "Использование медицинских изделий:")

    footer = ttk.Frame(right)
    footer.pack(fill="x", padx=10, pady=(0, 10))
    ttk.Button(footer, text="Сохранить файл", command=tab.save_file).pack(side="right")

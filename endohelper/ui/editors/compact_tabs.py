"""Компактные представления существующих вкладок редактора."""
import tkinter as tk
from tkinter import ttk

from endohelper.ui.app_utils import _bind_text_widget_shortcuts
from endohelper.ui.compact_dialogs import INK, NAVY, TEAL, WHITE, confirm_discard


def _label(parent, text):
    return ttk.Label(parent, text=text, foreground=NAVY, font=("Segoe UI", -13, "bold"))


def _button(parent, text, cmd):
    return ttk.Button(parent, text=text, style="EH.TButton", command=cmd, width=0)


def _line(parent):
    frame = ttk.Frame(parent)
    frame.pack(fill="x", pady=(0, 6))
    return frame


def _entry(parent, caption, var=None):
    row = _line(parent)
    _label(row, caption).pack(side="left")
    entry = ttk.Entry(row, textvariable=var, width=1, font=("Segoe UI", -14))
    entry.pack(side="left", fill="x", expand=True, padx=(9, 0))
    return entry


def _text(parent, size=16):
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True)
    text = tk.Text(frame, height=1, width=1, wrap="word", undo=True, font=("Segoe UI", -size),
                   fg=INK, bg=WHITE, padx=10, pady=6, spacing2=2, bd=0,
                   highlightthickness=1, highlightbackground="#bccdd7", highlightcolor=TEAL)
    scroll = ttk.Scrollbar(frame, command=text.yview)
    scroll.pack(side="right", fill="y")
    text.configure(yscrollcommand=scroll.set)
    text.pack(fill="both", expand=True)
    _bind_text_widget_shortcuts(text)
    return text


def _section(tab, variable, options):
    head = ttk.Frame(tab.frame)
    head.pack(fill="x", padx=12, pady=(9, 0))
    _label(head, "Раздел").pack(side="left")
    combo = ttk.Combobox(head, textvariable=variable, values=[name for name, _ in options],
                         width=31, state="readonly", font=("Segoe UI", -14))
    combo.pack(side="left", padx=9)
    combo.bind("<MouseWheel>", lambda e: "break")
    previous = variable.get()

    def reload(event=None):
        nonlocal previous
        if not confirm_discard(tab.owner, tab):
            variable.set(previous)
            return
        tab.load_file()
        previous = variable.get()

    combo.bind("<<ComboboxSelected>>", reload)
    _button(head, "Загрузить заново", reload).pack(side="right")
    _button(head, "Отменить правки", tab.reload_current).pack(side="right", padx=6)
    return head


def commit_form(tab):
    """Перенести текущую форму в данные вкладки, пока ещё без записи файла."""
    if not getattr(tab, "current_key", None) or not hasattr(tab, "save_current"):
        return True
    tab.owner._last_status_ok = True
    tab.save_current(silent=False)
    return tab.owner._last_status_ok


def _select_item(tab):
    indices = tab.lst.curselection()
    if not indices:
        return
    selected = indices[0]
    key = getattr(tab, "current_key", None)
    if key and tab.TAB_ID in tab.owner._dirty_tabs:
        current = tab._index_for_key(key)
        if current == selected:
            return
        if not commit_form(tab):
            tab._select_list_index(current)
            return
        # При переименовании save_current выделяет прежнюю строку.
        tab._select_list_index(selected)
    tab.on_select()


def _list(tab, title, add, remove, reorder=False):
    body = ttk.Frame(tab.frame)
    body.pack(fill="both", expand=True, padx=12, pady=10)
    left = ttk.Frame(body, width=234)
    left.pack(side="left", fill="y", padx=(0, 14))
    left.pack_propagate(False)
    _label(left, title).pack(anchor="w", pady=(0, 5))
    controls = ttk.Frame(left)
    controls.pack(side="bottom", fill="x", pady=(6, 0))
    _button(controls, "+ Добавить", add).pack(side="left", fill="x", expand=True)
    _button(controls, "Удалить", remove).pack(side="left", fill="x", expand=True, padx=(5, 0))
    if reorder:
        order = ttk.Frame(left)
        order.pack(side="bottom", fill="x", pady=(6, 0))
        _button(order, "↑ Выше", tab.move_module_up).pack(side="left", fill="x", expand=True)
        _button(order, "↓ Ниже", tab.move_module_down).pack(side="left", fill="x", expand=True, padx=(5, 0))
    tab.lst = tk.Listbox(left, width=1, height=1, exportselection=False, activestyle="none", bd=0,
                         font=("Segoe UI", -14), fg=INK, selectbackground=TEAL, selectforeground=WHITE,
                         highlightbackground="#bccdd7")
    scroll = ttk.Scrollbar(left, command=tab.lst.yview)
    scroll.pack(side="right", fill="y")
    tab.lst.configure(yscrollcommand=scroll.set)
    tab.lst.pack(fill="both", expand=True)
    tab.lst.bind("<<ListboxSelect>>", lambda e: _select_item(tab))
    right = ttk.Frame(body)
    right.pack(fill="both", expand=True)
    return right


def templates(tab):
    _section(tab, tab.tpl_file_var, tab._tpl_options)
    form = _list(tab, "Варианты", tab.add_variant, tab.delete_variant)
    tab.ent_title = _entry(form, "Название")
    options = _line(form)
    for name, variable in (("Учитывать в заключении", tab.include_in_conclusion_var),
                           ("Выбирать по умолчанию", tab.default_base_var)):
        ttk.Checkbutton(options, text=name, variable=variable,
                        command=lambda: tab.owner.mark_dirty(tab.TAB_ID)).pack(side="left", padx=(0, 14))
    caption = _line(form)
    _label(caption, "Текст шаблона").pack(side="left")
    ttk.Label(caption, text="Поля в квадратных скобках заполняются автоматически.",
              foreground="#536879").pack(side="right")
    tab.txt_body = _text(form)


def modules(tab):
    head = _section(tab, tab.mod_file_var, tab._mod_options)
    _button(head, "Конструктор находок", lambda: tab.owner.master._compact.side.open_builder(
        parent=tab.owner)).pack(side="left", padx=4)
    tab.vars_label = ttk.Label(head, text="", foreground="#536879", width=1)
    tab.vars_label.pack(side="left", fill="x", expand=True)
    form = _list(tab, "Находки", tab.add_module, tab.delete_module, True)
    tab.ent_name = _entry(form, "Название")
    tab.ent_concl = _entry(form, "Заключение")
    actions = _line(form)
    _label(actions, "Изменения текста").pack(side="left")
    _button(actions, "Удалить поле", tab.delete_patch).pack(side="right")
    _button(actions, "+ Добавить поле", tab.add_patch).pack(side="right", padx=5)
    patch_area = _line(form)
    tab.lst_patches = tk.Listbox(patch_area, height=4, exportselection=False, font=("Segoe UI", -14),
                                 selectbackground=TEAL, activestyle="none", fg=INK, bd=0)
    scroll = ttk.Scrollbar(patch_area, command=tab.lst_patches.yview)
    scroll.pack(side="right", fill="y")
    tab.lst_patches.configure(yscrollcommand=scroll.set)
    tab.lst_patches.pack(fill="x", expand=True)
    tab.lst_patches.bind("<<ListboxSelect>>", lambda e: tab.on_patch_select())
    tab.op_var = tk.StringVar(value="append_field")
    tab.field_var = tk.StringVar(value="")
    line = _line(form)
    _label(line, "Поле").pack(side="left")
    tab.cmb_field = ttk.Combobox(line, textvariable=tab.field_var, width=17)
    tab.cmb_field.pack(side="left", padx=(6, 12))
    for label, op in (("Дописать", "append_field"), ("Заменить", "set_field"),
                      ("Вставить у курсора", "insert_text")):
        ttk.Radiobutton(line, text=label, variable=tab.op_var, value=op).pack(side="left", padx=3)
    _label(form, "Текст находки").pack(anchor="w", pady=(1, 4))
    tab.txt_value = _text(form)


def operation(tab):
    form = _list(tab, "Базы операций", tab.add_base, tab.delete_base)
    tab.ent_title = _entry(form, "Название базы", tab.title_var)
    line = _line(form)
    _label(line, "Таблица").pack(side="left")
    tab.cmb_table_source = ttk.Combobox(line, textvariable=tab.table_source_id_var, state="readonly")
    tab.cmb_table_source.pack(side="left", padx=8, fill="x", expand=True)
    _label(line, "Код услуги").pack(side="left")
    tab.ent_service_code = ttk.Entry(line, textvariable=tab.service_code_var, width=15)
    tab.ent_service_code.pack(side="left", padx=(8, 0))
    tab.ent_operation_name = _entry(form, "Операция", tab.operation_name_var)
    tab.ent_main_disease = _entry(form, "Основное заболевание", tab.main_disease_var)
    for name, caption in (("txt_operation_description", "Описание вмешательства"),
                          ("txt_operation_course", "Ход операции"),
                          ("txt_medical_devices", "Медицинские изделия")):
        _label(form, caption).pack(anchor="w", pady=(3, 2))
        setattr(tab, name, _text(form, 15))

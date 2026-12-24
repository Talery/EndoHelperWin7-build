"""Компактные окна профиля на экранах 4:3."""
import tkinter as tk
from tkinter import ttk, messagebox

from endohelper.ui.app_utils_tooltip import ToolTip

NAVY = "#193b55"
TEAL = "#087d75"
BACK = "#edf2f6"
INK = "#203449"
WHITE = "#ffffff"


def button(parent, text, command, primary=False):
    return tk.Button(parent, text=text, command=command, font=("Segoe UI", -13, "bold"),
                     bg=TEAL if primary else BACK, fg=WHITE if primary else NAVY, relief="flat",
                     activebackground="#06675e" if primary else "#cfe5ea",
                     activeforeground=WHITE if primary else NAVY, cursor="hand2",
                     bd=0, highlightthickness=0, padx=10, pady=4)


def shell(win, title):
    win.title("EndoHelper — " + title)
    win.minsize(820, 540)
    width, height = min(970, win.winfo_screenwidth() - 34), min(648, win.winfo_screenheight() - 108)
    x = max(0, (win.winfo_screenwidth() - width) // 2)
    y = max(0, (win.winfo_screenheight() - height - 46) // 2)
    win.geometry(f"{width}x{height}+{x}+{y}")
    win.configure(bg=BACK)
    style = ttk.Style(win)
    style.configure("EH.TNotebook.Tab", padding=(13, 6), font=("Segoe UI", -14, "bold"))
    style.map("EH.TNotebook.Tab", foreground=[("selected", TEAL), ("!selected", NAVY)])
    style.configure("EH.Treeview", rowheight=25, font=("Segoe UI", -14))
    style.configure("EH.TButton", padding=(5, 3), font=("Segoe UI", -13))
    bar = tk.Frame(win, bg=NAVY, padx=12, pady=7)
    bar.pack(fill="x")
    tk.Label(bar, text=title, bg=NAVY, fg=WHITE, font=("Segoe UI", -17, "bold")).pack(side="left", padx=(0, 15))
    foot = tk.Frame(win, bg=WHITE, padx=12, pady=6)
    foot.pack(side="bottom", fill="x")
    nb = ttk.Notebook(win, style="EH.TNotebook")
    nb.pack(fill="both", expand=True, padx=9, pady=8)
    return bar, foot, nb


def settings(win):
    bar, foot, nb = shell(win, "Настройки")
    win._notebook = nb
    tk.Label(bar, text=win._profile_label, font=("Segoe UI", -14, "bold"),
             fg="#9fe6d9", bg=NAVY).pack(side="left")
    def check_updates():
        from endohelper.ui.online_updates import check_for_online_updates

        app = win.master
        win._on_close()
        if not win.winfo_exists():
            app.after_idle(lambda: check_for_online_updates(app))

    win.update_button = button(bar, "Проверить обновления", check_updates, True)
    win.update_button.pack(side="right", padx=(8, 0))
    button(bar, "Очистить", lambda: win._search_var.set("")).pack(side="right")
    field = ttk.Entry(bar, textvariable=win._search_var, width=23, font=("Segoe UI", -14))
    field.pack(side="right", padx=8)
    field.bind("<Return>", lambda e: win._focus_first_search_match())
    win.bind("<Control-f>", lambda e: field.focus_set())
    tk.Label(bar, text="Поиск", fg=WHITE, bg=NAVY).pack(side="right")
    hint = tk.Label(bar, textvariable=win._search_hint_var, fg="#cde3ef", bg=NAVY,
                    anchor="e", width=1, font=("Segoe UI", -12))
    hint.pack(fill="x", expand=True, padx=10)

    def page(name):
        frame = ttk.Frame(nb)
        nb.add(frame, text=name)
        return frame, win._build_scrollable_tab_body(frame)

    op = win._mode_kind == "operation"
    win._tab_data, data = page("Таблицы операций" if op else "Файлы и папки")
    if op:
        win._tab_templates, files = page("Шаблоны и папки")
    else:
        win._tab_templates, files = win._tab_data, data
    win._tab_save = win._tab_templates
    win._tab_hotkeys, keys = page("Горячие клавиши")
    win._tab_profiles, profiles = page("Профили")
    win._build_data_tab(data)
    win._build_templates_tab(files)
    win._build_save_tab(files)
    win._build_hotkeys_tab(keys)
    win._build_profiles_tab(profiles)

    tk.Label(foot, textvariable=win._dirty_var, bg=WHITE, fg=NAVY, anchor="w",
             font=("Segoe UI", -13, "bold")).pack(side="left")
    button(foot, "Сохранить и закрыть", win._on_ok, True).pack(side="right")
    win.apply_button = button(foot, "Применить", win._on_apply_clicked)
    win.apply_button.pack(side="right", padx=7)
    button(foot, "Закрыть", win._on_close).pack(side="right")
    button(foot, "Проверить пути", win._validate_all).pack(side="right", padx=7)
    win.bind("<Escape>", lambda e: win._on_close())


def path_row(win, parent, key, title, variable, pick, open_path, reset, tab, terms):
    names = {"excel_path": "Таблица пациентов", "template_path": "Шаблон протокола",
             "consent_template_path": "Шаблон согласия", "texts_dir": "Тексты протокола",
             "default_save_dir": "Папка сохранения"}
    row = ttk.Frame(parent)
    row.pack(fill="x", padx=9, pady=3)
    ttk.Label(row, text=names.get(key, title), width=21, foreground=NAVY,
              font=("Segoe UI", -13, "bold")).pack(side="left")
    for caption, callback in (("Сбросить", reset), ("Открыть", open_path), ("Выбрать…", pick)):
        ttk.Button(row, text=caption, command=callback, width=10,
                   style="EH.TButton").pack(side="right", padx=(5, 0))
    status = ttk.Label(row, width=11, anchor="center")
    status.pack(side="right")
    entry = ttk.Entry(row, textvariable=variable, state="readonly", width=1, font=("Segoe UI", -14))
    entry.pack(fill="x", expand=True, side="left")
    win._path_entries[key] = entry
    win._status_labels[key] = status
    tip = ToolTip(entry, variable.get(), wraplength=480)

    def sync(*_):
        tip.text = variable.get()
        entry.xview_moveto(1)
        if win._trace_lock:
            return
        if key in ("default_save_dir", "texts_dir"):
            win._validate_dir_path(key, variable.get())
        else:
            extensions = win._TEMPLATE_EXTS if "template" in key else win._EXCEL_EXTS
            win._validate_file_path(key, variable.get(), extensions)

    variable.trace_add("write", sync)
    entry.bind("<Configure>", lambda e: entry.xview_moveto(1))
    win._register_search_target(tab=tab, keywords=list(terms) + [title, key, names.get(key, "")],
                                focus_callback=lambda: win._focus_path_entry(key))


def editor_shell(win):
    bar, foot, win.nb = shell(win, "Редактор протоколов")
    win.toolbar_frame = bar
    win._workspace = None
    win._dirty_label = ttk.Label(foot, foreground="#9d5100", background=WHITE, font=("Segoe UI", -13, "bold"))
    win._dirty_label.pack(side="right", padx=(10, 0))
    win.status = ttk.Label(foot, background=WHITE, anchor="w", width=1, font=("Segoe UI", -13))
    win.status.pack(fill="x", expand=True, side="left")
    win.update_dirty_status()
    win.protocol("WM_DELETE_WINDOW", lambda: close_editor(win))


def confirm_discard(win, tab=None):
    if not win._dirty_tabs or (tab and tab.TAB_ID not in win._dirty_tabs):
        return True
    names = tab.TAB_ID if tab else ", ".join(sorted(win._dirty_tabs))
    return messagebox.askyesno("Несохранённые изменения",
                               f"Изменения в «{names}» будут потеряны. Продолжить без сохранения?",
                               default="no", parent=win)


def close_editor(win):
    if confirm_discard(win):
        win.destroy()


def editor_toolbar(win):
    bar = win.toolbar_frame

    def switch(_):
        if confirm_discard(win):
            win._on_profile_selected()
        else:
            win._sync_profile_selector_from_master(win.master)

    if win.profile_items:
        combo = ttk.Combobox(bar, textvariable=win.profile_var, state="readonly", width=17,
                             values=[label for label, _ in win.profile_items], font=("Segoe UI", -14))
        combo.pack(side="left")
        combo.bind("<<ComboboxSelected>>", switch)
    win.save_button = button(bar, "Сохранить вкладку", win._save_current_tab, True)
    win.save_button.pack(side="right")
    button(bar, "Сохранить всё", win.save_all).pack(side="right", padx=7)
    more = ttk.Menubutton(bar, text="Ещё")
    menu = tk.Menu(more, tearoff=0)
    menu.add_command(label="История снимков…", command=win._open_snapshots_window)
    if win.mode_kind != "operation":
        menu.add_checkbutton(label="Дополнительно", command=win._toggle_advanced_tabs)
        menu.add_command(label="Обновить подсказки", command=win.refresh_variable_hints)
    menu.add_command(label="Папка текстов", command=lambda: messagebox.showinfo(
        "Папка текстов", win.texts_dir, parent=win))
    win._update_hotkeys_hint()
    menu.add_command(label="Горячие клавиши", command=lambda: messagebox.showinfo(
        "Горячие клавиши", win._hotkeys_hint_var.get().replace(" | ", "\n"), parent=win))
    more.configure(menu=menu)
    more.pack(side="right", padx=(6, 14))
    button(bar, "Снимок", win._create_snapshot_manual).pack(side="right")

"""Короткий модальный диалог сохранения выделенной фразы в профиль."""
import tkinter as tk
from tkinter import ttk
from typing import Callable

from endohelper.core.inline_forms import build_form, number_span
from endohelper.ui.compact_dialogs import BACK, INK, NAVY, TEAL, WHITE, button

TITLES = {"finding": "Новая находка", "toggle": "Новый флажок", "replace": "Замена фразы",
          "number": "Число", "template": "Шаблон фразы"}


def open_inline_dialog(parent, kind: str, selected: str,
                       commit: Callable[[str, dict], None]) -> tk.Toplevel:
    """Запрашивает название и сохраняет форму только после подтверждения."""
    win = tk.Toplevel(parent)
    win.title("EndoHelper — " + TITLES.get(kind, "Действие"))
    win.transient(parent)
    win.resizable(False, False)
    win.configure(bg=BACK)

    bar = tk.Frame(win, bg=NAVY, padx=14, pady=8)
    bar.pack(fill="x")
    tk.Label(bar, text=TITLES.get(kind, "Действие"), bg=NAVY, fg=WHITE,
             font=("Segoe UI", -16, "bold")).pack(anchor="w")
    body = tk.Frame(win, bg=WHITE, padx=14, pady=10)
    body.pack(fill="both", expand=True, padx=10, pady=(8, 0))

    def label(text):
        tk.Label(body, text=text, bg=WHITE, fg=NAVY, anchor="w",
                 font=("Segoe UI", -13, "bold")).pack(fill="x", pady=(5, 1))

    def text_box(height, value=""):
        box = tk.Text(body, height=height, width=62, wrap="word", font=("Segoe UI", -14),
                      bg=WHITE, fg=INK, relief="solid", bd=1, padx=6, pady=4)
        box.insert("1.0", value)
        box.pack(fill="x")
        return box

    def read(box):
        return box.get("1.0", "end-1c").strip()

    label("Название кнопки")
    win.name_var = tk.StringVar(win, value="")
    win.name_entry = ttk.Entry(body, textvariable=win.name_var, font=("Segoe UI", -14))
    win.name_entry.pack(fill="x")

    win.variable_var = tk.BooleanVar(win, value=False)
    win.description = win.conclusion = win.options = None
    if kind in ("number", "replace"):
        label("Исходный текст")
        win.source_text = text_box(3, selected)
        win.source_text.configure(state="disabled")
    if kind == "number":
        label("При включении этой кнопки программа запросит новое значение числа.")
    elif kind == "replace":
        label("Варианты замены (каждый с новой строки)")
        win.options = text_box(5)
    else:
        label("Описание")
        win.description = text_box(4, selected)
        if kind in ("finding", "toggle"):
            label("Заключение (необязательно)")
            win.conclusion = text_box(2)
        if kind == "finding":
            win.variable_check = tk.Checkbutton(
                body, text="Превратить число в описании в числовое поле",
                variable=win.variable_var, bg=WHITE, fg=NAVY, activebackground=WHITE,
                selectcolor=WHITE, font=("Segoe UI", -13), anchor="w")

            def sync_variable(_=None):
                if win.description.edit_modified():
                    win.description.edit_modified(False)
                if number_span(read(win.description)) is not None:
                    if not win.variable_check.winfo_ismapped():
                        win.variable_check.pack(fill="x", pady=(7, 0))
                else:
                    win.variable_var.set(False)
                    win.variable_check.pack_forget()

            win.description.bind("<<Modified>>", sync_variable)
            sync_variable()

    tk.Label(body, text="Сохраните в профиле только обезличенный текст. "
                        "Текущий текст протокола не изменится.",
             bg=WHITE, fg=TEAL, justify="left", wraplength=560,
             font=("Segoe UI", -12)).pack(fill="x", pady=(10, 2))
    win.error_label = tk.Label(body, text="", bg=WHITE, fg="#a33516", justify="left",
                               wraplength=560, height=2, font=("Segoe UI", -13, "bold"))
    win.error_label.pack(fill="x", pady=(2, 0))

    win.name_var.trace_add("write", lambda *_: win.error_label.configure(text=""))
    foot = tk.Frame(win, bg=BACK, padx=10, pady=9)
    foot.pack(fill="x")

    def save():
        win.error_label.configure(text="")
        kwargs = {}
        try:
            if kind == "finding":
                kwargs = {"description": read(win.description),
                          "conclusion": read(win.conclusion),
                          "variable": bool(win.variable_var.get())}
            elif kind == "toggle":
                kwargs = {"description": read(win.description), "conclusion": read(win.conclusion)}
            elif kind == "replace":
                kwargs = {"options": read(win.options)}
            elif kind == "template":
                kwargs = {"description": read(win.description)}
            form = build_form(kind, selected, **kwargs)
            commit(win.name_var.get().strip(), form)
        except (ValueError, OSError) as exc:
            win.error_label.configure(text=str(exc) or "Не удалось сохранить данные.")
            return
        win.destroy()

    win.save_button = button(foot, "Сохранить", save, True)
    win.save_button.pack(side="right")
    win.cancel_button = button(foot, "Отмена", win.destroy)
    win.cancel_button.pack(side="right", padx=7)
    win.bind("<Escape>", lambda e: win.destroy())
    win.update_idletasks()
    width = max(620, win.winfo_reqwidth())
    height = win.winfo_reqheight() + (30 if kind == "finding" and not win.variable_check.winfo_manager() else 0)
    x = max(0, (win.winfo_screenwidth() - width) // 2)
    y = max(0, (win.winfo_screenheight() - height - 40) // 2)
    win.geometry(f"{width}x{height}+{x}+{y}")
    win.grab_set()
    win.name_entry.focus_set()
    return win

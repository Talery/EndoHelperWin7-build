import tkinter as tk
from tkinter import ttk


def install_text_shortcuts(root: tk.Misc) -> None:
    def _do(widget: tk.Misc, seq: str):
        try:
            widget.event_generate(seq)
        except Exception:
            pass

    def _is_entry(w):
        return isinstance(w, (tk.Entry, ttk.Entry, ttk.Combobox))

    def _is_text(w):
        return isinstance(w, tk.Text)

    def _select_all(w):
        try:
            if _is_text(w):
                w.tag_add("sel", "1.0", "end-1c")
                w.mark_set("insert", "1.0")
                w.see("insert")
            elif _is_entry(w):
                w.selection_range(0, "end")
                w.icursor("end")
        except Exception:
            pass

    def _copy(w):
        if _is_text(w) or _is_entry(w):
            _do(w, "<<Copy>>")

    def _paste(w):
        if _is_text(w) or _is_entry(w):
            _do(w, "<<Paste>>")

    def _cut(w):
        if _is_text(w) or _is_entry(w):
            _do(w, "<<Cut>>")

    def _undo(w):
        if _is_text(w):
            try:
                w.edit_undo()
            except Exception:
                _do(w, "<<Undo>>")
        elif _is_entry(w):
            _do(w, "<<Undo>>")

    def _redo(w):
        if _is_text(w):
            try:
                w.edit_redo()
            except Exception:
                _do(w, "<<Redo>>")
        elif _is_entry(w):
            _do(w, "<<Redo>>")

    def _class_ctrl_handler(event):
        w = event.widget
        if not (_is_text(w) or _is_entry(w)):
            return None

        ks = (event.keysym or "").lower()
        ch = event.char

        vk_map = {
            65: _select_all,  # A
            67: _copy,  # C
            86: _paste,  # V
            88: _cut,  # X
            90: _undo,  # Z
            89: _redo,  # Y
        }
        action = vk_map.get(event.keycode)
        if action:
            action(w)
            return "break"

        if ks == "c":
            _copy(w)
            return "break"
        if ks == "v":
            _paste(w)
            return "break"
        if ks == "x":
            _cut(w)
            return "break"
        if ks == "a":
            _select_all(w)
            return "break"
        if ks == "z":
            _undo(w)
            return "break"
        if ks == "y":
            _redo(w)
            return "break"

        ru_char_map = {
            "\u0441": _copy,
            "\u0421": _copy,
            "\u043c": _paste,
            "\u041c": _paste,
            "\u0447": _cut,
            "\u0427": _cut,
            "\u044f": _undo,
            "\u042f": _undo,
            "\u0444": _select_all,
            "\u0424": _select_all,
        }
        action = ru_char_map.get(ch)
        if action:
            try:
                action(w)
            except Exception:
                pass
            return "break"
        return None

    root.bind_class("Text", "<Control-KeyPress>", _class_ctrl_handler, add="+")
    root.bind_class("Entry", "<Control-KeyPress>", _class_ctrl_handler, add="+")
    root.bind_class("TEntry", "<Control-KeyPress>", _class_ctrl_handler, add="+")
    root.bind_class("TCombobox", "<Control-KeyPress>", _class_ctrl_handler, add="+")

    def show_menu(event):
        w = event.widget
        menu = getattr(root, "_text_ctx_menu", None)
        if menu is None:
            menu = root._text_ctx_menu = tk.Menu(root, tearoff=0)
        else:
            menu.delete(0, "end")
        for label, seq in (("Вырезать", "<<Cut>>"), ("Копировать", "<<Copy>>"), ("Вставить", "<<Paste>>"),
                           ("", ""), ("Отменить", "<<Undo>>"), ("Повторить", "<<Redo>>")):
            if label:
                menu.add_command(label=label, command=lambda action=seq: _do(w, action))
            else:
                menu.add_separator()
        extend = getattr(w, "extend_context_menu", None)
        if extend:
            try:
                menu._source_event = event
            except Exception:
                pass
            extend(menu)

        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            try:
                menu.grab_release()
            except Exception:
                pass

    root.bind_class("Text", "<Button-3>", show_menu)
    root.bind_class("Entry", "<Button-3>", show_menu)
    root.bind_class("TEntry", "<Button-3>", show_menu)
    root.bind_class("TCombobox", "<Button-3>", show_menu)


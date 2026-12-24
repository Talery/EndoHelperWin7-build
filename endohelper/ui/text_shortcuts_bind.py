import tkinter as tk
from tkinter import ttk


def bind_text_widget_shortcuts(widget: tk.Misc) -> None:
    def _is_entry(w):
        return isinstance(w, (tk.Entry, ttk.Entry, ttk.Combobox))

    def _is_text(w):
        return isinstance(w, tk.Text)

    def _is_disabled_text(w):
        if not _is_text(w):
            return False
        try:
            return str(w.cget("state")) == "disabled"
        except Exception:
            return False

    def _copy(w):
        try:
            w.event_generate("<<Copy>>")
        except Exception:
            pass

    def _paste(w):
        if _is_disabled_text(w):
            return
        try:
            w.event_generate("<<Paste>>")
        except Exception:
            pass

    def _cut(w):
        if _is_disabled_text(w):
            return
        try:
            w.event_generate("<<Cut>>")
        except Exception:
            pass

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

    def _undo(w):
        if _is_text(w):
            try:
                w.edit_undo()
            except Exception:
                try:
                    w.event_generate("<<Undo>>")
                except Exception:
                    pass
        elif _is_entry(w):
            try:
                w.event_generate("<<Undo>>")
            except Exception:
                pass

    def _redo(w):
        if _is_text(w):
            try:
                w.edit_redo()
            except Exception:
                try:
                    w.event_generate("<<Redo>>")
                except Exception:
                    pass
        elif _is_entry(w):
            try:
                w.event_generate("<<Redo>>")
            except Exception:
                pass

    def _bind(seq, handler):
        widget.bind(seq, handler, add="+")

    def handler_factory(action):
        def handler(event):
            w = event.widget
            action(w)
            return "break"

        return handler

    for seq in ("<Control-c>", "<Control-C>"):
        _bind(seq, handler_factory(_copy))
    for seq in ("<Control-v>", "<Control-V>"):
        _bind(seq, handler_factory(_paste))
    for seq in ("<Control-x>", "<Control-X>"):
        _bind(seq, handler_factory(_cut))
    for seq in ("<Control-a>", "<Control-A>"):
        _bind(seq, handler_factory(_select_all))

    ru_keysym_map = {
        "Cyrillic_es": _copy,
        "Cyrillic_ES": _copy,
        "Cyrillic_em": _paste,
        "Cyrillic_Em": _paste,
        "Cyrillic_che": _cut,
        "Cyrillic_Che": _cut,
        "Cyrillic_ya": _undo,
        "Cyrillic_Ya": _undo,
        "Cyrillic_ef": _select_all,
        "Cyrillic_Ef": _select_all,
    }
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

    def ctrl_keypress(event):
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
            action(event.widget)
            return "break"
        ks = event.keysym
        action = ru_keysym_map.get(ks)
        if action:
            action(event.widget)
            return "break"
        ch = event.char
        action = ru_char_map.get(ch)
        if action:
            action(event.widget)
            return "break"
        return None

    widget.bind("<Control-KeyPress>", ctrl_keypress, add="+")

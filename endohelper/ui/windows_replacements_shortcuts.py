import tkinter as tk


class ReplacementsWindowShortcutsMixin:
    _RU_CTRL_MAP = {
        "Cyrillic_es": "c",  # с -> copy
        "Cyrillic_em": "v",  # м -> paste
        "Cyrillic_che": "x",  # ч -> cut
        "Cyrillic_ef": "a",  # ф -> select all
        "Cyrillic_ya": "z",  # я -> undo
        "cyrillic_es": "c",
        "cyrillic_em": "v",
        "cyrillic_che": "x",
        "cyrillic_ef": "a",
        "cyrillic_ya": "z",
    }

    def _bind_ctrl_shortcuts(self, widget: tk.Widget) -> None:
        # Ensure Ctrl+C/V/X/A/Z work on Russian layout inside this window.
        widget.bind("<KeyPress>", self._on_ctrl_key, add=True)

    def _on_ctrl_key(self, event: tk.Event):
        try:
            if not (event.state & 0x4):  # Control
                return
        except Exception:
            return

        target = self._RU_CTRL_MAP.get(getattr(event, "keysym", ""))
        if not target:
            keycode = getattr(event, "keycode", None)
            target = {
                65: "a",  # A
                67: "c",  # C
                86: "v",  # V
                88: "x",  # X
                90: "z",  # Z
            }.get(keycode)
        if not target:
            return

        try:
            if target == "c":
                event.widget.event_generate("<<Copy>>")
            elif target == "v":
                event.widget.event_generate("<<Paste>>")
            elif target == "x":
                event.widget.event_generate("<<Cut>>")
            elif target == "a":
                event.widget.event_generate("<<SelectAll>>")
            elif target == "z":
                event.widget.event_generate("<<Undo>>")
        except Exception:
            return
        return "break"

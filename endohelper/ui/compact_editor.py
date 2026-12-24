"""Один текстовый редактор. Границы полей Word задаются метками Tk, не переводами строк."""
from __future__ import annotations

import tkinter as tk
from contextlib import contextmanager
from difflib import SequenceMatcher
from typing import Callable, Dict


class ProtocolEditor(tk.Text):
    def __init__(self, master, changed: Callable[[str], None]):
        super().__init__(
            master, wrap="word", undo=True, maxundo=80, width=1, height=1,
            relief="flat", borderwidth=0, highlightthickness=0, padx=16, pady=10,
            fg="#203449", bg="white", selectbackground="#28668a", selectforeground="white",
            insertbackground="#087d75", spacing2=3, spacing3=9, exportselection=False,
        )
        self.changed = changed
        self.titles = {}
        self._internal = False
        self._native = self._w + "_text"
        self.tk.call("rename", self._w, self._native)
        self.tk.createcommand(self._w, self._dispatch)
        self.tag_configure("finding", background="#dcf4ed", foreground="#08675c")
        self.tag_raise("sel")
        self.resize_text(16)

    def destroy(self) -> None:
        self.tk.deletecommand(self._w)
        super().destroy()

    def resize_text(self, pixels: int) -> None:
        self.configure(font=("Segoe UI", -pixels))
        self.tag_configure("heading", font=("Segoe UI", -pixels, "bold"), foreground="#173e55")

    @contextmanager
    def _updating(self):
        # Откат не должен пересекать смену профиля или изменение набора находок.
        self._internal = True
        try:
            yield
        finally:
            self.edit_reset()
            self._internal = False

    def show_sections(self, titles: Dict[str, str]) -> None:
        if list(self.titles.items()) == list(titles.items()):
            return
        with self._updating():
            for section in self.titles:
                self.mark_unset(section + "_start", section + "_end")
            self.titles = dict(titles)
            self.delete("1.0", "end")
            positions = {}
            for section, title in titles.items():
                if positions:
                    self.insert("end", "\n", ())
                self.insert("end", title.rstrip(".: ") + ". ", ("heading",))
                positions[section] = self.index("end-1c")
            for section, pos in positions.items():
                for suffix, gravity in (("_start", "left"), ("_end", "right")):
                    self.mark_set(section + suffix, pos)
                    self.mark_gravity(section + suffix, gravity)
            if positions:
                self.mark_set("insert", next(iter(positions.values())))
            self.yview_moveto(0)

    def read(self, section: str) -> str:
        if section not in self.titles:
            return ""
        return self.get(section + "_start", section + "_end")

    def write(self, section: str, value: str) -> None:
        if section not in self.titles:
            return
        start, end = section + "_start", section + "_end"
        with self._updating():
            self.delete(start, end)
            if value:
                self.insert(start, value, ())

    def highlight(self, section: str, base: str) -> None:
        if section not in self.titles:
            return
        start = section + "_start"
        self.tag_remove("finding", start, section + "_end")
        text = self.read(section)
        if not base or base == text or max(len(base), len(text)) > 3500:
            return
        for op, _, _, i, j in SequenceMatcher(None, base, text).get_opcodes():
            if op in ("insert", "replace") and j - i >= 3:
                self.tag_add("finding", f"{start}+{i}c", f"{start}+{j}c")

    def contains(self, section: str, first: str, last: str) -> bool:
        return (section in self.titles and self.compare(section + "_start", "<=", first)
                and self.compare(first, "<=", last) and self.compare(last, "<=", section + "_end"))

    def _dispatch(self, command, *args):
        # Команда виджета перехватывает также вставку мышью, Ctrl+V и Delete.
        call = self.tk.call
        if self._internal:
            return call(self._native, command, *args)
        if command == "edit" and args and args[0] in ("undo", "redo"):
            old = {s: self.read(s) for s in self.titles}
            self._internal = True
            try:
                result = call(self._native, command, *args)
            finally:
                self._internal = False
            for key, value in old.items():
                if value != self.read(key):
                    self.changed(key)
            return result
        if command not in ("insert", "delete", "replace"):
            return call(self._native, command, *args)
        first = self.index(args[0])
        last = first
        if command != "insert":
            if command == "delete" and len(args) > 2:
                return ""
            last = self.index(args[1] if len(args) > 1 else first + "+1c")
        for key in self.titles:
            if self.contains(key, first, last):
                result = call(self._native, command, *args)
                self.tag_remove("heading", key + "_start", key + "_end")
                self.changed(key)
                return result
        self.bell()
        return ""


class SectionText:
    """Совместимость с обращениями контроллера к одному полю и вставкой по курсору."""
    def __init__(self, editor: ProtocolEditor, key: str):
        self.editor = editor
        self.key = key

    def get(self, first, last):
        return self.editor.read(self.key)

    def set_section_value(self, value: str):
        self.editor.write(self.key, value)

    def delete(self, first, last):
        self.editor.write(self.key, "")

    def insert(self, index, value):
        if index == "1.0":
            self.editor.write(self.key, value)
        elif self.key in self.editor.titles:
            self.editor.insert(self.index("insert"), value)
            self.editor.see(self.key + "_end")

    def index(self, index):
        if self.editor.contains(self.key, "insert", "insert"):
            return self.editor.index("insert")
        return self.key + "_end"

    def edit_separator(self):
        self.editor.edit_separator()

    def focus_set(self):
        self.editor.focus_set()

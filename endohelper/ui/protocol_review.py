"""Замечания по оформлению. Пользователь сам решает, что исправить."""
import tkinter as tk
from tkinter import ttk

from endohelper.core.smart_protocol import Issue, check_text, compare_modules
from endohelper.ui.compact_dialogs import button, NAVY, BACK, WHITE


class Review:
    def __init__(self, workspace):
        self.ui = workspace
        self.app = workspace.app
        self.shown = False

    def fields(self):
        a = self.app
        if a._is_operation_mode():
            return {"course": ("Ход операции", a.txt_operation_course),
                    "devices": ("Медицинские изделия", a.txt_operation_medical_devices),
                    "conclusion": ("Описание операции", a.txt_conclusion)}
        return dict({s: (t, self.ui.editor) for s, t in self.ui.editor.titles.items()},
                    conclusion=("Заключение", a.txt_conclusion))

    def clear(self):
        if self.shown:
            for _, widget in self.fields().values():
                widget.tag_remove("check_mark", "1.0", "end")
            self.shown = False

    def inspect(self):
        a = self.app
        if getattr(a, "_conclusion_job", None):
            a.after_cancel(a._conclusion_job)
            a._run_rebuild_conclusion()
        sections = {s: self.ui.editor.read(s) for s in a._sections()}
        if a._is_operation_mode():
            sections = {"course": a.protocol_get_operation_course_text()}
            if a.protocol_get_operation_medical_devices_text().strip():
                sections["devices"] = a.protocol_get_operation_medical_devices_text()
        conclusion = a.protocol_get_conclusion_text()
        items = check_text(sections, conclusion, a.profile_var.get() == "gastroscopy")
        if a._is_operation_mode() and not conclusion.strip():
            items.append(Issue("conclusion", "empty", "Описание операции пусто."))
        definitions = {s: getattr(a, s + "_modules", {}) for s in a._sections()}
        selected = a._selected_modules_by_section()
        erosion_warnings = {i.section for i in items if i.code == "mismatch"}
        items.extend(compare_modules(sections, conclusion, selected, definitions, a.module_params, erosion_warnings))
        for key, names in selected.items():
            if names and a.protocol_is_section_manual_override(key):
                if sections[key].strip() == a.protocol_build_section_text(key, selected_modules=[]).strip():
                    items.append(Issue(key, "missing", "Есть выбранные находки, но текст совпадает с базовым."))
        if self.ui.drafts.mismatch():
            items.insert(0, Issue("", "patient", "После правки сменился пациент или источник. Сверьте весь текст."))
        return items

    def mark(self, item, focus=False):
        if item.section not in self.fields():
            return
        _, widget = self.fields()[item.section]
        start, stop = "1.0", "end-1c"
        if widget is self.ui.editor:
            start, stop = item.section + "_start", item.section + "_end"
        at = widget.search(item.fragment, start, stopindex=stop) if item.fragment else ""
        if at and item.code == "duplicate":
            at = widget.search(item.fragment, f"{at}+{len(item.fragment)}c", stopindex=stop) or at
        if at:
            widget.tag_configure("check_mark", background="#ffe7a0", foreground="#654000")
            widget.tag_raise("sel")
            widget.tag_add("check_mark", at, f"{at}+{len(item.fragment)}c")
            self.shown = True
        if focus:
            widget.focus_set()
            widget.mark_set("insert", at or start)
            widget.see(at or start)

    def run(self, action=""):
        self.clear()
        items = self.inspect()
        if not items and action:
            return True
        win = self.dialog(items, action)
        win.wait_window()
        return win.allowed

    def dialog(self, items, action=""):
        a = self.app
        fields = self.fields()
        win = tk.Toplevel(a)
        win.transient(a)
        win.title("Проверка протокола")
        win.allowed = False
        win.configure(bg=BACK)
        win.geometry("710x365+%d+%d" % (max(0, (a.winfo_screenwidth()-710)//2),
                                        max(0, (a.winfo_screenheight()-410)//2)))
        win.minsize(570, 260)
        tk.Label(win, text=f"Проверка протокола   ·   Замечаний {len(items)}", anchor="w",
                 font=("Segoe UI", -17, "bold"), bg=NAVY, fg=WHITE, padx=14, pady=10).pack(fill="x")
        buttons = tk.Frame(win, bg=BACK)
        buttons.pack(side="bottom", fill="x", padx=10, pady=9)
        tk.Label(win, text="Сверьте формулировки вручную. Проверка использует текстовые правила.",
                 bg=BACK, fg=NAVY, anchor="w").pack(fill="x", padx=12, pady=8)
        area = tk.Frame(win, bg=WHITE)
        area.pack(fill="both", expand=True, padx=10)
        listing = tk.Listbox(area, font=("Segoe UI", -14), bg=WHITE, fg=NAVY, bd=0,
                             selectbackground="#087d75", exportselection=False, activestyle="none")
        y = ttk.Scrollbar(area, command=listing.yview)
        y.pack(side="right", fill="y")
        x = ttk.Scrollbar(area, orient="horizontal", command=listing.xview)
        x.pack(side="bottom", fill="x")
        listing.configure(yscrollcommand=y.set, xscrollcommand=x.set)
        listing.pack(fill="both", expand=True)
        for item in items:
            title = fields[item.section][0] if item.section else "Пациент"
            listing.insert("end", f"  {title}  —  {item.message}")
            self.mark(item)
        if not items:
            listing.insert("end", "  По заданным правилам замечаний нет.")
        listing.selection_set(0)

        def jump(*_):
            index = listing.curselection()
            win.destroy()
            if items and index:
                self.mark(items[index[0]], True)

        def proceed():
            win.allowed = True
            win.destroy()

        button(buttons, "К тексту" if items else "Закрыть", jump, True).pack(side="right")
        if action:
            button(buttons, action + " всё равно", proceed).pack(side="left")
        listing.bind("<Double-1>", jump)
        win.bind("<Escape>", lambda e: win.destroy())
        win.bind("<Return>", jump)
        listing.focus_set()
        win.grab_set()
        return win

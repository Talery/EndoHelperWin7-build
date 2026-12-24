"""Сверка текущего протокола с пациентом без сохранения черновиков."""
import os
from tkinter import messagebox
from typing import Optional, Tuple


OP_FIELDS = ("operation_protocol_no", "operation_start_time", "operation_end_time",
             "operation_anesthesiologist", "operation_assistant")


class DraftSession:
    def __init__(self, ui):
        self.ui = ui
        self.a = a = ui.app
        self.ready = False
        self.owner = self.origin = self.verified = None
        self.widgets = (ui.editor, a.txt_conclusion, a.txt_operation_course, a.txt_operation_medical_devices)
        for widget in self.widgets:
            widget.bind("<<Modified>>", self.modified, add="+")
        for k in OP_FIELDS:
            getattr(a, k + "_var").trace_add("write", self.changed)
        for k in ("study_no", "excel_path", "sheet_name", "use_active_sheet", "operation_base"):
            getattr(a, k + "_var").trace_add("write", self.source_changed)

    def scope(self) -> Tuple:
        a = self.a
        if a._is_operation_mode():
            try:
                table = a._resolve_study_table_context()
            except ValueError:
                table = {}
            return (a.profile_var.get(), os.path.normcase(table.get("excel_path", "")),
                    table.get("sheet_name", ""), table.get("use_active_sheet", False),
                    a.study_no_var.get().strip(), a.operation_base_var.get())
        return (a.profile_var.get(), os.path.normcase(a.excel_path_var.get().strip()),
                a.sheet_name_var.get(), a.use_active_sheet_var.get(), a.study_no_var.get().strip(), "")

    def identity(self) -> Optional[Tuple]:
        if self.verified and self.verified[0] == self.scope():
            return self.verified[1]
        return None

    def mismatch(self) -> bool:
        return bool(self.origin and (self.origin != self.scope() or
                                     (self.owner and self.identity() and self.owner != self.identity())))

    def start(self) -> None:
        self.owner = self.origin = None
        for widget in self.widgets:
            widget.edit_reset()
            widget.edit_modified(False)
        self.ready = True
        self.ui.review.clear()
        self.label()

    def pause(self) -> None:
        self.ready = False
        self.owner = self.origin = self.verified = None

    def label(self) -> None:
        self.ui.draft_button.configure(text="Сверить пациента" if self.mismatch() else "Без автосохранения")

    def modified(self, event) -> None:
        if event.widget.edit_modified():
            event.widget.edit_modified(False)
            self.changed()

    def changed(self, *_) -> None:
        if not self.ready:
            return
        self.ui.review.clear()
        if self.origin is None:
            self.origin, self.owner = self.scope(), self.identity()

    def source_changed(self, *_) -> None:
        if self.ready:
            self.verified = None
            self.label()

    def found(self, path: str, number: str, sheet: str, active: bool, fio: str, birth: str) -> None:
        if not self.ready or not fio or not number or number != self.a.study_no_var.get().strip():
            return
        scope = self.scope()
        key = (scope, os.path.normcase(path), sheet, active, fio, birth)
        self.verified = (scope, key)
        if self.origin == scope and self.owner is None:
            self.owner = key
        self.label()
        if self.mismatch():
            self.ui.status("Сменился пациент. Проверьте текст или сбросьте протокол.", "ERR")

    def open(self) -> None:
        if not self.mismatch():
            messagebox.showinfo("Без автосохранения",
                                "При закрытии программы или смене профиля текст будет потерян. "
                                "Для сохранения документа нажмите «Сформировать».", parent=self.a)
            return
        if messagebox.askyesno("Смена пациента", "Начать новый протокол? Текущий текст будет сброшен.",
                               default="no", parent=self.a):
            self.reset_new()

    def reset_new(self) -> None:
        if self.a._is_operation_mode():
            for widget in self.widgets[1:]:
                widget.delete("1.0", "end")
                widget.edit_reset()
            for field in OP_FIELDS:
                getattr(self.a, field + "_var").set("")
            self.a._sync_operation_description_from_selected_base(force=True)
            self.start()
        else:
            self.a.reset_protocol_defaults()

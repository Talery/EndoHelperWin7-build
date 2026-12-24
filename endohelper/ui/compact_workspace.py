"""Компактная компоновка 4:3 поверх штатных контроллеров EndoHelper."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox

from endohelper.ui.app_ui_profiles_spinner import CircleSpinner
from endohelper.ui.app_utils_tooltip import ToolTip
from endohelper.ui.compact_editor import ProtocolEditor, SectionText
from endohelper.ui.compact_findings import FindingsPanel

NAVY = "#193b55"
TEAL = "#087d75"
INK = "#203449"
PAPER = "#ffffff"
BACK = "#edf2f6"
BORDER = "#cfdee6"


def _button(parent, text, callback, dark=False):
    return tk.Button(
        parent, text=text, command=callback, bd=0, relief="flat", padx=10, pady=5,
        font=("Segoe UI", -13, "bold"), cursor="hand2", highlightthickness=0,
        bg=NAVY if dark else BACK, fg=PAPER if dark else NAVY,
        activebackground="#305873" if dark else "#d7ede9",
        activeforeground=PAPER if dark else TEAL,
    )


class CompactWorkspace:
    def __init__(self, app):
        self.app = app
        self.font_size = 16
        self.collapsed = False
        self.operation = False
        self._mark_job = None
        self._profile = None

    def build(self) -> None:
        a = self.app
        a._tooltips = []
        # Включить и при старте, и при восстановлении настроек следующего профиля.
        a.auto_conclusion_var.set(True)
        a.auto_conclusion_var.trace_add("write", self._keep_auto_conclusion)
        a.build_menu()
        a.configure(bg=BACK)
        style = ttk.Style(a)
        style.configure("Compact.TFrame", background=PAPER)
        style.configure("Compact.TLabel", background=PAPER, foreground=INK, font=("Segoe UI", -14, "bold"))
        style.configure("Compact.TButton", font=("Segoe UI", -13), padding=(6, 4))
        self._header()
        self._footer()
        a.run_panel_host = tk.Frame(a, bg=PAPER)
        a.run_panel_host.pack(fill="x")
        a._build_run_panel(a.run_panel_host)
        a.ent_no.configure(font=("Segoe UI", -16, "bold"))
        for btn in (a.btn_consent, a.btn_preview, a.btn_generate):
            btn.configure(style="Compact.TButton", width=0)
        for btn in (a.btn_consent, a.btn_preview, a.btn_generate, a.btn_print):
            btn.pack_forget()
            btn.pack(side="left", padx=3)
        self.reset = _button(a.btn_print.master, "Сбросить", self._reset)
        self._log_window()

        self.body = tk.Frame(a, bg=BACK)
        self.body.pack(fill="both", expand=True, padx=10, pady=8)
        self.side = FindingsPanel(self.body, self)
        self.paper = tk.Frame(self.body, bg=PAPER, highlightbackground=BORDER, highlightthickness=1)
        self.paper.pack(side="left", fill="both", expand=True)
        self.conclusion = ttk.Frame(self.paper, style="Compact.TFrame")
        self.conclusion.pack(side="bottom", fill="x")
        a._build_conclusion_ui(self.conclusion)
        self._style_conclusion()
        self._editor()
        from endohelper.ui.draft_session import DraftSession
        from endohelper.ui.protocol_review import Review

        self.review = Review(self)
        self.drafts = DraftSession(self)
        a.refresh_profile_ui()

    def _header(self):
        a = self.app
        bar = tk.Frame(a, bg=NAVY)
        bar.pack(fill="x")
        tk.Label(bar, text=" + ", font=("Segoe UI", -17, "bold"), bg=TEAL, fg=PAPER).pack(
            side="left", padx=(12, 4))
        tk.Label(bar, text="EndoHelper", bg=NAVY, fg=PAPER, font=("Segoe UI", -16, "bold")).pack(
            side="left", padx=(0, 5))
        from endohelper import __version__

        number = __version__.partition("-compact-test")[2]
        tk.Label(bar, text=("ТЕСТ " + number).strip(), bg=NAVY, fg="#8ce1d2", font=("Segoe UI", -11, "bold")).pack(
            side="left", padx=(0, 14))
        settings = _button(bar, "Настройки", a.open_settings_hub, True)
        settings.pack(side="right", padx=8)

        def show_menu(event):
            self.settings_menu.tk_popup(settings.winfo_rootx(),
                                        settings.winfo_rooty() + settings.winfo_height())
            return "break"

        settings.bind("<Button-3>", show_menu)
        settings.bind("<Shift-F10>", show_menu)
        a._tooltips.append(ToolTip(settings, "Правая кнопка мыши или Shift+F10 — дополнительные команды"))

        from endohelper.features import is_enabled
        if is_enabled("protocol_editor"):
            _button(bar, "Редактор", a.open_protocol_editor, True).pack(side="right")
        a._profile_buttons = {}
        for spec in a._iter_profiles():
            btn = _button(bar, spec.button_label, lambda key=spec.profile_id: a.switch_profile(key), True)
            btn.pack(side="left", padx=2, pady=6)
            a._profile_buttons[spec.profile_id] = btn
        a.run_progress = CircleSpinner(bar)
        a.run_progress.configure(bg=NAVY, fg="#c2dedc")
        a.run_progress.pack(side="left", padx=4)

    def _footer(self):
        a = self.app
        statusbar = tk.Frame(a, bg="#e1ebf0")
        statusbar.pack(side="bottom", fill="x")
        _button(statusbar, "Журнал", self.show_log).pack(side="right", padx=6)
        self.check_button = _button(statusbar, "Проверить", lambda: self.review.run())
        self.check_button.pack(side="left", padx=4)
        self.draft_button = _button(statusbar, "Без автосохранения", lambda: self.drafts.open())
        self.draft_button.pack(side="left")
        self.options = tk.Frame(statusbar, bg=statusbar["bg"])
        self.options.pack(side="right")
        self.message = tk.Label(statusbar, text="Готово", bg="#e1ebf0", fg=NAVY,
                                font=("Segoe UI", -13), anchor="w", width=1)
        self.message.pack(fill="both", expand=True, padx=12)
        self.message.bind("<Button-1>", lambda event: self.show_log())

    def attach_patient_caption(self, row):
        # Две строки занимают высоту кнопки печати даже при длинном ответе поиска.
        a = self.app
        self.patient = ttk.Frame(row, width=1, height=37)
        self.patient.pack_propagate(False)
        self.patient.pack(side="left", fill="x", expand=True, padx=4)
        label = a.study_lookup_label
        label.configure(width=1, anchor="w", justify="left", font=("Segoe UI", -12))
        label.pack(in_=self.patient, fill="both", expand=True)
        label.lift()
        self.patient.bind("<Configure>", lambda e: label.configure(wraplength=max(1, e.width - 6)))
        tip = ToolTip(label, a.study_lookup_caption_var.get())
        a._tooltips.append(tip)

        def update_tip(*_):
            tip.text = a.study_lookup_caption_var.get()
            tip._hide()

        a.study_lookup_caption_var.trace_add("write", update_tip)

    def _keep_auto_conclusion(self, *_):
        if not self.app.auto_conclusion_var.get():
            self.app.auto_conclusion_var.set(True)

    def option(self, text, variable, command=None):
        return tk.Checkbutton(
            self.options, text=text, variable=variable, command=command,
            font=("Segoe UI", -13), bg=self.options["bg"], fg=NAVY,
            activebackground=self.options["bg"], anchor="w", highlightthickness=0,
        )

    def _reset(self):
        if messagebox.askyesno("Сбросить протокол?", "Восстановить базовые описания и убрать находки?",
                               parent=self.app):
            self.app.reset_protocol_defaults()
            self.side.query.set("")
            self.reflow()

    def _log_window(self):
        self.log = tk.Toplevel(self.app)
        self.log.withdraw()
        self.log.title("EndoHelper - Журнал")
        self.log.protocol("WM_DELETE_WINDOW", self.log.withdraw)
        self.log.bind("<Escape>", lambda event: self.log.withdraw())
        self.app._build_log_panel(self.log)
        self.app.status_txt.configure(height=16, width=86)

    def show_log(self):
        self.log.deiconify()
        self.log.lift()
        self.app.status_txt.see("end")

    def status(self, text, tag):
        if hasattr(self, "message"):
            self.message.configure(text=" ".join(str(text).split()), fg={
                "ERR": "#ad3029", "OK": TEAL}.get(tag, NAVY))

    def _style_conclusion(self):
        a = self.app
        a.conclusion_text_label.configure(style="Compact.TLabel")
        a.btn_refresh_conclusion.configure(style="Compact.TButton")
        a.conclusion_dragdrop_hint_label.configure(wraplength=530)
        for t in (a.txt_conclusion, a.txt_operation_course, a.txt_operation_medical_devices):
            t.configure(width=1, font=("Segoe UI", -15), bg="#f6fafc", fg=INK, padx=9, pady=4,
                        bd=0, highlightbackground=BORDER, highlightcolor=TEAL, highlightthickness=1)
        for widget in (a.txt_conclusion.master.master, a.txt_conclusion.master,
                       a.conclusion_text_label.master):
            widget.configure(style="Compact.TFrame")

    def _editor(self):
        a = self.app
        self.document = tk.Frame(self.paper, bg=PAPER)
        head = tk.Frame(self.document, bg=PAPER)
        head.pack(fill="x", padx=12, pady=7)
        tk.Label(head, text="Описание исследования", fg=NAVY, bg=PAPER,
                 font=("Segoe UI", -16, "bold")).pack(side="left")
        self.expand = _button(head, "На всю ширину", self.toggle_panel)
        self.expand.pack(side="right", padx=(8, 0))
        _button(head, "А+", lambda: self.zoom(1)).pack(side="right")
        self.size = tk.Label(head, text=str(self.font_size), width=3, bg=PAPER, fg=NAVY)
        self.size.pack(side="right")
        _button(head, "А−", lambda: self.zoom(-1)).pack(side="right")
        _button(head, "Отменить ввод", self._undo).pack(side="right", padx=8)
        tk.Frame(self.document, height=1, bg=BORDER).pack(fill="x")
        self.tint = tk.BooleanVar(a, value=True)
        self.highlight_option = self.option("Подсветка находок", self.tint, self.paint)
        def edited(key):
            a.on_text_edited(section=key)
            if hasattr(self, "drafts"):
                self.drafts.changed()

        self.editor = ProtocolEditor(self.document, edited)
        self.editor.extend_context_menu = self._selection_actions
        self.editor.bind("<Double-Button-1>", self._edit_finding)
        bar = ttk.Scrollbar(self.document, command=self.editor.yview)
        bar.pack(side="right", fill="y")
        self.editor.configure(yscrollcommand=bar.set)
        self.editor.pack(fill="both", expand=True)
        for key in self.side.keys:
            setattr(a, "txt_" + key, SectionText(self.editor, key))

    def _selection_actions(self, menu: tk.Menu) -> None:
        from endohelper.core.inline_forms import number_span

        editor = self.editor
        hit = None
        event = getattr(menu, "_source_event", None)
        if event is not None and not self.operation:
            hit = self._hit_at_event(event)
        bounds = editor.tag_ranges("sel")
        selected = editor.get(*bounds).strip() if len(bounds) == 2 else ""
        section = next((s for s in editor.titles if len(bounds) == 2 and editor.contains(s, *bounds)), None)
        if hit:
            hit_section, hit_name, hit_index = hit
            menu.add_separator()
            menu.add_command(
                label=f"Изменить находку «{hit_name}»…",
                command=lambda s=hit_section, n=hit_name, i=hit_index: self._open_finding(s, n, i))
        if self.operation or not section or not selected:
            return
        menu.add_separator()
        for kind, label in (("finding", "Создать находку…"), ("toggle", "Создать переключатель…"),
                            ("replace", "Добавить вариант замены…"), ("number", "Сделать число изменяемым…"),
                            ("template", "Сохранить как шаблон…")):
            enabled = kind != "number" or number_span(selected) is not None
            menu.add_command(label=label, state="normal" if enabled else "disabled",
                             command=lambda k=kind: self.side.open_inline(section, k, selected))

    def _hit_at_event(self, event):
        from endohelper.ui.finding_hit import finding_at

        editor = self.editor
        try:
            pos = editor.index(f"@{event.x},{event.y}")
        except tk.TclError:
            return None
        box = editor.bbox(pos)
        if not box or not (box[0] <= event.x < box[0] + box[2]
                           and box[1] <= event.y < box[1] + box[3]):
            return None
        for section in editor.titles:
            if not editor.contains(section, pos, pos + "+1c"):
                continue
            offset = len(editor.get(section + "_start", pos))
            hit = finding_at(self.app, section, offset)
            if hit:
                return section, hit[0], hit[1]
        return None

    def _open_finding(self, section, name, index=0):
        from endohelper.core.finding_forms import FindingModule

        module = getattr(self.app, section + "_modules")[name]
        if isinstance(module, FindingModule):
            self.side.open_instances(section, name, module.form, initial_index=index)
        else:
            self.side.open_form(section, name)

    def _edit_finding(self, event):
        if self.operation:
            return
        hit = self._hit_at_event(event)
        if not hit:
            return
        self._open_finding(*hit)
        return "break"

    def _undo(self):
        try:
            self.editor.edit_undo()
        except tk.TclError:
            self.status("Нет ручных правок для отмены", "INFO")

    def zoom(self, step):
        self.font_size = max(13, min(22, self.font_size + step))
        self.size.configure(text=str(self.font_size))
        self.editor.resize_text(self.font_size)
        self.app.txt_conclusion.configure(font=("Segoe UI", 1 - self.font_size))

    def toggle_panel(self):
        self.collapsed = not self.collapsed
        self._panel_visibility()

    def _panel_visibility(self):
        self.side.pack_forget()
        if not self.operation and not self.collapsed:
            self.side.pack(side="right", fill="y", before=self.paper, padx=(10, 0))
        self.expand.configure(text="Находки" if self.collapsed else "На всю ширину")

    def prepare_sections(self):
        a = self.app
        profile = a.profile_var.get()
        if self._profile is not None and self._profile != profile:
            for field in (a.txt_conclusion, a.txt_operation_course, a.txt_operation_medical_devices):
                field.delete("1.0", "end")
                field.edit_reset()
        keys = a._sections()
        names = a._get_section_titles()
        titles = {k: names.get(k) or self.side.keys[k] for k in keys}
        self.editor.show_sections(titles)
        self.side.show_groups(titles)

    def refresh(self):
        a = self.app
        profile = a.profile_var.get()
        for key, btn in a._profile_buttons.items():
            btn.configure(bg=TEAL if profile == key else NAVY, disabledforeground=PAPER)
        self.patient.pack_forget()
        self.patient.pack(side="left", fill="x", expand=True, padx=4)
        self.operation = a._is_operation_mode()
        if self._profile != profile:
            self.side.query.set("")
            self.side.canvas.yview_moveto(0)
            self._profile = profile
            self.collapsed = False
        self._panel_visibility()
        self.prepare_sections()
        self.document.pack_forget()
        self.conclusion.pack_configure(fill="both" if self.operation else "x", expand=self.operation)
        if self.operation:
            self.reset.pack_forget()
            self.highlight_option.pack_forget()
            a.txt_conclusion.configure(height=6)
            a.txt_operation_course.configure(height=4)
            a.txt_operation_medical_devices.configure(height=2)
            a.conclusion_text_label.configure(text="Описание операции")
        else:
            self.document.pack(fill="both", expand=True)
            self.highlight_option.pack(side="left", padx=6)
            a.conclusion_text_label.configure(text="Заключение")
            if a.btn_consent.winfo_manager():
                a.btn_consent.pack_configure(before=a.btn_preview, padx=3)
                self.reset.pack(side="left", before=a.btn_consent, padx=(0, 9))
            else:
                self.reset.pack(side="left", before=a.btn_preview, padx=(0, 9))
        self.reflow()

    def show_bases(self):
        self.side.show_bases()

    def render_rows(self, section, rows):
        self.side.render(section, rows)
        self.reflow()

    def reflow(self):
        self.side.layout()
        self.schedule_paint()

    def schedule_paint(self):
        if self._mark_job is None:
            self._mark_job = self.app.after_idle(self.paint)

    def paint(self):
        self._mark_job = None
        a = self.app
        for key in self.editor.titles:
            base = ""
            if (self.tint.get() and a._selected_modules_list(key)
                    and not a.protocol_is_section_manual_override(key)):
                base = a.protocol_build_section_text(key, selected_modules=[])
            self.editor.highlight(key, base)

import tkinter as tk
from tkinter import ttk

from endohelper.ui.app_ui_operation_controls import AppUIOperationControlsMixin
from endohelper.ui.app_utils import ToolTip


class AppUIControlsRunPanelMixin(AppUIOperationControlsMixin):
    def _build_run_panel(self, root):
        # Generation controls panel.
        compact = getattr(self, "_compact", None)
        frm = ttk.Frame(root) if compact else ttk.LabelFrame(root, text="Управление")
        frm.pack(fill="x", pady=0 if compact else 6)

        top = ttk.Frame(frm)
        top.pack(fill="x", padx=10, pady=4 if compact else (8, 4))

        left = ttk.Frame(top)
        left.pack(side="left", fill="x", expand=True)

        row = ttk.Frame(left)
        row.pack(fill="x")
        right = ttk.Frame(row if compact else top)
        right.pack(side="right")

        ttk.Label(row, text="№ исследования:").pack(side="left", padx=(0, 6))
        self.ent_no = ttk.Entry(row, textvariable=self.study_no_var, width=8 if compact else 24)
        self.ent_no.pack(side="left")
        self.btn_open_table = ttk.Button(
            row,
            text="...",
            width=2,
            style="InsertSquare.TButton",
            command=self.open_excel_table,
        )
        self.btn_open_table.pack(side="left", padx=(6, 10))
        table_tip = ToolTip(self.btn_open_table, "Открыть таблицу", wraplength=480)

        def _update_table_tip(_event):
            table_tip.text = self._table_button_hint()

        self.btn_open_table.bind("<Enter>", _update_table_tip, add="+")
        self.ent_no.bind("<Return>", lambda e: self.generate())

        self.lbl_operation_protocol_no = ttk.Label(row, text="№ протокола операции:")
        self.lbl_operation_protocol_no.pack(side="left", padx=(0, 6))
        self.ent_operation_protocol_no = ttk.Entry(
            row,
            textvariable=self.operation_protocol_no_var,
            width=12,
        )
        self.ent_operation_protocol_no.pack(side="left")
        self._attach_tooltip(
            self.ent_operation_protocol_no,
            "Введите номер протокола операции вручную.",
        )

        self._attach_tooltip(
            self.ent_no,
            "Введите номер исследования и нажмите Enter для формирования.",
        )

        if compact:
            self.chk_ignore_empty = compact.option("Игнорировать пустые поля", self.ignore_empty_var)
            self.chk_ignore_empty.pack(side="left", padx=14)
        else:
            self.chk_ignore_empty = ttk.Checkbutton(
                row,
                text="Игнорировать пустые поля",
                variable=self.ignore_empty_var,
            )
            self.chk_ignore_empty.pack(side="left", padx=14)
            self.chk_auto_conclusion = ttk.Checkbutton(
                row,
                text="Авто-заключение",
                variable=self.auto_conclusion_var,
                command=self.rebuild_conclusion,
            )
            self.chk_auto_conclusion.pack(side="left", padx=14)

        self.operation_row = ttk.Frame(left)
        self.operation_row.pack(fill="x", pady=(6, 0))

        ttk.Label(self.operation_row, text="База:").pack(side="left", padx=(0, 6))
        self.cmb_operation_base = ttk.Combobox(
            self.operation_row,
            textvariable=self.operation_base_var,
            state="readonly",
            width=24 if compact else 34,
        )
        self.cmb_operation_base.pack(side="left")
        self._attach_tooltip(
            self.cmb_operation_base,
            "Выберите базу для операционного протокола.",
        )
        self.cmb_operation_base.bind("<<ComboboxSelected>>", self._on_operation_base_changed)

        ttk.Label(self.operation_row, text="Начало (HH:MM):").pack(side="left", padx=(12, 6))
        self.ent_operation_start_time = ttk.Entry(
            self.operation_row,
            textvariable=self.operation_start_time_var,
            width=8,
        )
        self.ent_operation_start_time.pack(side="left")
        self.ent_operation_start_time.bind(
            "<KeyRelease>",
            lambda e: self._autoformat_operation_time_var("operation_start_time_var", widget=e.widget),
            add="+",
        )
        self.ent_operation_start_time.bind(
            "<FocusOut>",
            lambda e: self._autoformat_operation_time_var("operation_start_time_var", widget=e.widget),
            add="+",
        )

        ttk.Label(self.operation_row, text="Окончание (HH:MM):").pack(side="left", padx=(12, 6))
        self.ent_operation_end_time = ttk.Entry(
            self.operation_row,
            textvariable=self.operation_end_time_var,
            width=8,
        )
        self.ent_operation_end_time.pack(side="left")
        self.ent_operation_end_time.bind(
            "<KeyRelease>",
            lambda e: self._autoformat_operation_time_var("operation_end_time_var", widget=e.widget),
            add="+",
        )
        self.ent_operation_end_time.bind(
            "<FocusOut>",
            lambda e: self._autoformat_operation_time_var("operation_end_time_var", widget=e.widget),
            add="+",
        )

        self.study_lookup_caption_var = tk.StringVar(value="Пациент: —")
        self.study_lookup_label = ttk.Label(
            row if compact else left,
            textvariable=self.study_lookup_caption_var,
            style="Muted.TLabel",
        )
        if compact:
            compact.attach_patient_caption(row)
        else:
            self.study_lookup_label.pack(fill="x", pady=(6, 0))

        self.btn_generate = ttk.Button(
            right,
            text="Сформировать",
            width=14,
            style="Primary.TButton",
            command=self.generate,
        )
        self.btn_generate.pack(side="left", padx=(0, 6))
        self._attach_tooltip(
            self.btn_generate,
            "Сформировать и сохранить документ по выбранному шаблону.",
        )
        self.btn_consent = ttk.Button(
            right,
            text="Согласие",
            width=12,
            command=self.generate_consent,
        )
        self.btn_consent.pack(side="left", padx=6)
        self._attach_tooltip(
            self.btn_consent,
            "Открыть окно печати согласия по отдельному шаблону.",
        )
        self.btn_preview = ttk.Button(
            right,
            text="Предпросмотр",
            width=14,
            command=self.preview,
        )
        self.btn_preview.pack(side="left", padx=6)
        self._attach_tooltip(
            self.btn_preview,
            "Открыть предпросмотр без сохранения файла.",
        )
        if compact:
            self.btn_print = tk.Button(
                right, text="Печать", command=self.print_last, font=("Segoe UI", -14, "bold"),
                bg="#087d75", fg="white", bd=0, padx=24, pady=5, relief="flat", cursor="hand2",
                activebackground="#05645d", activeforeground="white",
            )
        else:
            self.btn_print = ttk.Button(right, text="Печать", width=12, command=self.print_last)
        self.btn_print.pack(side="left", padx=(6, 0))
        self._attach_tooltip(
            self.btn_print,
            "Открыть диалог печати по текущим данным.",
        )

        def _queue_lookup(*_args):
            try:
                self.queue_study_lookup()
            except Exception:
                pass

        for var_name in (
            "study_no_var", "excel_path_var", "sheet_name_var", "use_active_sheet_var", "operation_base_var",
        ):
            var = getattr(self, var_name, None)
            if var is None or not hasattr(var, "trace_add"):
                continue
            try:
                var.trace_add("write", _queue_lookup)
            except Exception:
                pass

        self.refresh_operation_mode_ui()
        self.queue_study_lookup(delay_ms=80)

    def _table_button_hint(self) -> str:
        if not self._is_operation_mode():
            return "Открыть таблицу"
        try:
            table = self._resolve_study_table_context()
        except ValueError as exc:
            return str(exc)
        sheet = "Активный лист Excel" if table["use_active_sheet"] else table["sheet_name"]
        return f"Открыть таблицу — {table['source_title']}\n{table['excel_path']}\n{sheet}".rstrip()

    def _attach_tooltip(self, widget, text: str) -> None:
        if widget is None or not str(text or "").strip():
            return
        try:
            tooltip = ToolTip(widget, text)
        except Exception:
            return
        items = getattr(self, "_tooltips", None)
        if not isinstance(items, list):
            items = []
            self._tooltips = items
        items.append(tooltip)

    def focus_study_no(self):
        # Focus study number field.
        try:
            if self.ent_no:
                self.ent_no.focus_set()
                self.ent_no.icursor("end")
        except Exception:
            pass

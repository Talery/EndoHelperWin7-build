import tkinter as tk
from tkinter import ttk

from endohelper.features import is_enabled
from endohelper.ui.app_ui_protocol_panel_base import AppUIProtocolPanelBaseMixin


class AppUIProtocolPanelConclusionMixin(AppUIProtocolPanelBaseMixin):
    def _build_conclusion_ui(self, parent):
        # Conclusion block UI.
        frm = ttk.Frame(parent)
        frm.pack(fill="both", expand=True, padx=6, pady=6)

        conclusion_header = ttk.Frame(frm)
        conclusion_header.pack(fill="x", pady=(0, 2))
        self.conclusion_text_label = ttk.Label(
            conclusion_header,
            text="Заключение (авто или вручную):",
        )
        self.conclusion_text_label.pack(side="left", anchor="w")
        self.btn_refresh_conclusion = ttk.Button(
            conclusion_header,
            text="Обновить",
            width=12,
            command=self.refresh_conclusion_on_demand,
        )
        self.btn_refresh_conclusion.pack(side="right")
        is_operation_mode = self._is_operation_mode_active_for_conclusion()

        self.txt_conclusion = self._create_scrolled_text(frm, height=3)
        self.txt_conclusion.bind("<KeyRelease>", self._on_conclusion_text_edited)

        self.operation_course_text_label = ttk.Label(frm, text="Ход операции (можно редактировать):")
        self.operation_course_text_label.pack(anchor="w", pady=(6, 2))
        self.txt_operation_course = self._create_scrolled_text(frm, height=6)
        self.operation_course_text_wrap = getattr(self.txt_operation_course, "master", None)
        self.txt_operation_course.bind("<KeyRelease>", lambda _e: self.on_text_edited(section="stomach"))

        self.operation_medical_devices_text_label = ttk.Label(
            frm,
            text="Использованные мед изделия (можно редактировать):",
        )
        self.operation_medical_devices_text_label.pack(anchor="w", pady=(6, 2))
        self.txt_operation_medical_devices = self._create_scrolled_text(frm, height=3)
        self.operation_medical_devices_text_wrap = getattr(self.txt_operation_medical_devices, "master", None)

        self.operation_anesthesiologist_row = ttk.Frame(frm)
        self.operation_anesthesiologist_row.pack(fill="x", padx=6, pady=(6, 0))
        ttk.Label(self.operation_anesthesiologist_row, text="Врач-анестезиолог:").pack(side="left", padx=(0, 6))
        self.ent_operation_anesthesiologist = ttk.Entry(
            self.operation_anesthesiologist_row,
            textvariable=self.operation_anesthesiologist_var,
            width=15,
        )
        self.ent_operation_anesthesiologist.pack(side="left")
        attach_tooltip = getattr(self, "_attach_tooltip", None)
        if callable(attach_tooltip):
            try:
                attach_tooltip(self.ent_operation_anesthesiologist, "Введите врача-анестезиолога вручную.")
            except Exception:
                pass

        self.operation_assistant_row = ttk.Frame(frm)
        self.operation_assistant_row.pack(fill="x", padx=6, pady=(6, 0))
        ttk.Label(self.operation_assistant_row, text="Ассистент:").pack(side="left", padx=(0, 6))
        self.ent_operation_assistant = ttk.Entry(
            self.operation_assistant_row,
            textvariable=self.operation_assistant_var,
            width=15,
        )
        self.ent_operation_assistant.pack(side="left")
        if callable(attach_tooltip):
            try:
                attach_tooltip(self.ent_operation_assistant, "Введите ассистента вручную (необязательно).")
            except Exception:
                pass

        self.conclusion_dragdrop_hint_var = tk.StringVar(value="")
        self.conclusion_dragdrop_hint_label = ttk.Label(
            frm,
            textvariable=self.conclusion_dragdrop_hint_var,
            style="Muted.TLabel",
            wraplength=980,
        )
        if not is_operation_mode:
            self.conclusion_dragdrop_hint_label.pack(anchor="w", pady=(4, 0))

        if (not is_operation_mode) and is_enabled("conclusion_dragdrop"):
            bind_dragdrop = getattr(self, "bind_conclusion_dragdrop", None)
            if callable(bind_dragdrop):
                try:
                    bind_dragdrop()
                except Exception:
                    pass

    def _build_footer_hint(self, root):
        # Placeholders hint.
        ttk.Label(
            root,
            text=(
                "Плейсхолдеры в шаблоне: {{PatientName}}, {{BirthDate}}, {{PatientAddress}}, {{Address}}, {{Department}}, {{ProtocolNum}}, {{DeviceNum}}, "
                "{{DoctorName}}, {{NurseName}}, {{Date}}, {{EsophagusText}}, {{StomachText}}, {{DuodenumText}}, {{ConclusionText}}, "
                "{{OperationProtocolNum}}, {{StudyNum}}, {{OperationStartDateTime}}, {{OperationEndDateTime}}, "
                "{{OperationDuration}}, {{OperationCode}}, {{OperationName}}, {{OperationMainDisease}}, "
                "{{OperationDescription}}, {{OperationCourse}}, {{OperationMedicalDevices}}, {{AnesthesiologistName}}, "
                "{{AssistantName}}"
            ),
            foreground="#444",
            wraplength=1020,
        ).pack(fill="x", padx=12, pady=(0, 10))

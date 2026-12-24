"""Вкладка сводки параметров исследования."""
import tkinter as tk
from tkinter import ttk

from endohelper.core.exam_parameters import load_parameters
from endohelper.ui.compact_dialogs import BACK, NAVY, WHITE, button

ACTION_TITLES = {
    "append": "дописать",
    "paragraph": "заменить абзац",
    "phrase": "заменить фразу",
    "conclusion": "только заключение",
}


class ExamTab:
    TAB_ID = "Параметры исследования"

    def __init__(self, owner) -> None:
        self.owner = owner
        self.app = owner.master
        self.frame = ttk.Frame(owner.nb)
        owner.nb.add(self.frame, text=self.TAB_ID)
        self._build()

    def _build(self) -> None:
        self.frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(2, weight=1)

        top = tk.Frame(self.frame, bg=WHITE)
        top.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 6))
        tk.Label(top, text="Параметры исследования", bg=WHITE, fg=NAVY,
                 font=("Segoe UI", 14, "bold")).pack(side="left")

        bar = tk.Frame(self.frame, bg=WHITE)
        bar.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 6))
        button(bar, "Конструктор параметров", self._open_builder, primary=True).pack(side="left")
        button(bar, "Обновить", self.refresh).pack(side="left", padx=(8, 0))
        tk.Label(
            bar,
            text="Варианты описания можно изменить на вкладке «Основной текст».",
            bg=WHITE, fg=NAVY, justify="left", wraplength=510,
        ).pack(side="left", padx=(12, 0))

        body = tk.Frame(self.frame, bg=BACK)
        body.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)

        self.text = tk.Text(
            body, wrap="word", bg=WHITE, fg=NAVY, relief="flat",
            font=("Segoe UI", -15), padx=10, pady=8,
        )
        self.text.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(body, orient="vertical", command=self.text.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.text.configure(yscrollcommand=scroll.set, state="disabled")
        self.refresh()

    def save_file(self) -> None:
        """Совместимость с общим интерфейсом вкладок."""
        return None

    def _open_builder(self) -> None:
        window = self.app._compact.side.open_parameter_builder(parent=self.owner)
        if window is not None:
            window.wait_window()
        self.refresh()

    def refresh(self) -> None:
        profile = self.app.profile_var.get()
        try:
            forms = load_parameters(self.owner.texts_dir, profile)
        except (ValueError, OSError) as exc:
            self.owner._set_status(str(exc), ok=False)
            forms = {}
        box = self.text
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.tag_configure("section", foreground="#087d75", font=("Segoe UI", -16, "bold"),
                          spacing1=12, spacing3=4)
        for section in self.owner.visible_sections:
            title = self.owner.section_titles.get(section, section)
            box.insert("end", title + "\n", "section")
            variants = self.app._section_variants(section)
            if profile == "colonoscopy" and section == "duodenum":
                line = "Глубина осмотра — " + ", ".join([*variants, "Купол не достигнут"])
            elif profile == "bronchoscopy" and section == "esophagus":
                line = "Доступ — " + ", ".join(variants)
            elif len(variants) > 1:
                line = "Варианты — " + ", ".join(variants)
            else:
                line = "Один вариант описания. Переключатель скрыт."
            box.insert("end", line + "\n")
            for name, form in forms.get(section, {}).items():
                action = ACTION_TITLES[form["action"]]
                fields = ", ".join(field["label"] for field in form["fields"])
                box.insert("end", f"• {name} — {action} ({fields})\n")
        box.configure(state="disabled")

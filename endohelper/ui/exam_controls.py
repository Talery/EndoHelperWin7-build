"""Быстрые переключатели вариантов и параметров исследования Compact."""
from __future__ import annotations

import json
import tkinter as tk
from tkinter import font, ttk
from typing import Any, Callable, Dict, List, Tuple

from endohelper.core.exam_parameters import incomplete_values
from endohelper.core.finding_forms import FindingModule
from endohelper.ui.exam_details import edit_details

WHITE, NAVY, TEAL = "#ffffff", "#193b55", "#087d75"
LIGHT = "#edf2f6"
GENITIVE = ("восходящей ободочной кишки", "печёночного изгиба", "селезёночного изгиба",
            "поперечной ободочной кишки", "нисходящей ободочной кишки",
            "сигмовидной кишки", "прямой кишки")

_INTEGRATED = {
    "Эрозивный эзофагит": "Лос-Анджелес (эзофагит)",
    "ВРВП": "Сохендра–Бинмёллер (ВРВП)",
    "Атрофия": "Кимура–Такемото (атрофия)",
    "Язва желудка": "Форрест (кровотечение)",
    "Язва": "Форрест (кровотечение)",
    "Язвенный дефект": "Форрест (кровотечение)",
    "Язва ДПК": "Форрест (кровотечение)",
    "Язвенный дефект ДПК": "Форрест (кровотечение)",
}


class ExamControls(tk.Frame):
    """Панель управления исследованием для правой колонки 252 px."""

    def __init__(self, parent: tk.Misc, panel: Any, section: str) -> None:
        super().__init__(parent, bg=WHITE, width=250, height=1)
        self.panel, self.section = panel, section
        self.app = panel.app
        self._key = None
        self._dialog = None
        self._font = font.Font(self, family="Segoe UI", size=-13)
        self.refresh()

    def _params(self) -> dict:
        return self.app.module_params.get(self.section, {})

    def _values(self, name: str, kind: str = "exam") -> dict:
        state_key = "__classifications__" if kind == "classification" else "__exam__"
        raw = self._params().get(state_key, {}).get(name)
        return json.loads(raw) if raw else {}

    def _change(self, name: str, values: Dict[str, str], kind: str = "exam") -> None:
        if kind == "classification":
            self.panel.change_classification(self.section, name, values)
            return
        self.panel.change_parameter(self.section, name, values)

    def _choose(self, name: str) -> None:
        self.panel.choose_variant(self.section, name)

    def refresh(self) -> None:
        """Синхронизирует панель с состоянием приложения без чтения файлов."""
        a = self.app
        profile = a.profile_var.get()
        variants = a._section_variants(self.section)
        choice = a._section_choice_var(self.section).get()
        forms = getattr(a, "exam_parameters", {}).get(self.section, {})
        classification_forms = getattr(a, "classifications", {}).get(self.section, {})
        exam = self._params().get("__exam__", {})
        classifications = self._params().get("__classifications__", {})
        if profile == "gastroscopy" and classification_forms:
            modules = getattr(a, self.section + "_modules", {})
            integrated = {
                _INTEGRATED[name] for name, module in modules.items()
                if name in _INTEGRATED and isinstance(module, FindingModule)
                and module.form.get("omit_norm")
            }
            classification_forms = {
                name: form for name, form in classification_forms.items()
                if name in classifications or name not in integrated
            }
        key = (profile, tuple(variants), choice, tuple(forms.items()),
               tuple(classification_forms.items()), tuple(exam.items()),
               tuple(classifications.items()))
        if key == self._key:
            return
        self._key = key
        for widget in self.winfo_children():
            widget.destroy()
        self._build(profile, variants, choice, forms, classification_forms)
        if not self.winfo_children():
            self.configure(height=1)
            self.pack_propagate(False)
        else:
            self.pack_propagate(True)

    def _build(self, profile: str, variants: Dict[str, Any], choice: str,
               forms: Dict[str, Any], classification_forms: Dict[str, Any] = None) -> None:
        incomplete = incomplete_values(self._params())
        if profile == "colonoscopy" and self.section == "duodenum":
            self._build_duodenum(variants, choice, incomplete)
        elif (profile == "gastroscopy" and self.section == "stomach"
              and {"Норма", "Оперированный желудок"} == set(variants)
              and "[NORM_" not in variants["Норма"]):
            self._stomach_check(choice)
        elif len(variants) > 1:
            if profile == "bronchoscopy" and self.section == "esophagus":
                self._heading("Доступ")
                short = {"Трансназально": "Через нос", "Трансорально": "Через рот", "Через ТСТ": "ТСТ"}
                items = [(short.get(n, n), n, n == choice) for n in variants]
            else:
                items = [(n, n, n == choice) for n in variants]
            self._button_grid(items, lambda key, active: self._choose(key))
        for name, form in forms.items():
            self._parameter(name, form, self._values(name))
        if classification_forms:
            self._heading("Классификации")
            for name, form in classification_forms.items():
                self._parameter(name, form, self._values(name, "classification"), "classification")

    def _heading(self, text: str) -> None:
        tk.Label(self, text=text, bg=WHITE, fg=NAVY, font=("Segoe UI", -12, "bold"),
                 anchor="w").pack(fill="x", padx=5, pady=(3, 1))

    def _button(self, parent: tk.Misc, text: str, command: Any, active: bool = False,
                wrap: int = 228) -> tk.Button:
        return tk.Button(parent, text=text, command=command, font=self._font, bd=0, relief="flat",
                      highlightthickness=0, padx=5, pady=3, wraplength=wrap, justify="left",
                      anchor="w", cursor="hand2",
                      bg=TEAL if active else LIGHT, fg=WHITE if active else NAVY,
                      activebackground="#06675e" if active else "#ccece6",
                      activeforeground=WHITE if active else "#07574f")

    def _button_grid(self, items: List[Tuple[str, str, bool]],
                     select: Callable[[str, bool], None]) -> None:
        if not items:
            return
        box = tk.Frame(self, bg=WHITE)
        box.pack(fill="x", padx=4, pady=(2, 0))
        maxw = max(self._font.measure(t) for t, _, _ in items) + 18
        cols = max(1, min(len(items), 240 // max(44, maxw)))
        wrap = max(54, 240 // cols - 14)
        for col in range(cols):
            box.columnconfigure(col, weight=1, uniform="exam")
        for i, (text, key, active) in enumerate(items):
            btn = self._button(box, text, lambda k=key, a=active: select(k, a), active, wrap)
            btn.grid(row=i // cols, column=i % cols, sticky="nsew", padx=1, pady=1)

    def _stomach_check(self, choice: str) -> None:
        active = choice == "Оперированный желудок"
        var = tk.BooleanVar(self, value=active)

        def toggle() -> None:
            var.set(active)
            self._choose("Норма" if active else "Оперированный желудок")

        cb = tk.Checkbutton(self, text="Оперированный желудок", variable=var,
                            command=toggle,
                            bg=WHITE, fg=NAVY, activebackground=WHITE, activeforeground=TEAL,
                            selectcolor="#a9e5da", highlightthickness=0, bd=0,
                            anchor="w", justify="left", wraplength=222, font=self._font)
        cb.pack(fill="x", padx=3, pady=(2, 0))

    def _build_duodenum(self, variants: Dict[str, str], choice: str,
                        incomplete: Dict[str, str]) -> None:
        self._heading("Глубина осмотра")
        locked = bool(incomplete)
        if variants:
            items = [(n, n, n == choice and not locked) for n in variants]
            self._button_grid(items, lambda key, active: self._choose(key))
        b = self._button(self, "Купол не достигнут…", self._open_incomplete, active=locked, wrap=228)
        b.pack(fill="x", padx=5, pady=(2, 0))

    def _parameter(self, name: str, form: Dict[str, Any], values: Dict[str, str],
                   kind: str = "exam") -> None:
        fields = form.get("fields") or []
        if not fields:
            return
        first, key = fields[0], fields[0].get("key", "")
        extra = len(fields) > 1
        if first.get("type") == "check":
            active = values.get(key) == "1"
            row = tk.Frame(self, bg=WHITE)
            row.pack(fill="x", padx=3, pady=(3, 0))
            var = tk.BooleanVar(row, value=active)
            cb = tk.Checkbutton(row, text=name, variable=var,
                                command=lambda: self._click_param(name, form, key, "1", active, var, kind),
                                bg=WHITE, fg=NAVY, activebackground=WHITE, activeforeground=TEAL,
                                selectcolor="#a9e5da", highlightthickness=0, bd=0,
                                anchor="w", justify="left", wraplength=190 if active and extra else 222,
                                font=self._font)
            cb.pack(side="left", fill="x", expand=True)
            if active and extra:
                self._button(row, "…", lambda: self._edit_param(name, form, values, kind),
                             wrap=20).pack(side="right", padx=(2, 0))
            return
        row = tk.Frame(self, bg=WHITE)
        row.pack(fill="x", padx=4, pady=(3, 0))
        tk.Label(row, text=name, bg=WHITE, fg=NAVY, anchor="w", justify="left",
                 wraplength=190 if active_choice(values, key, first) and extra else 222,
                 font=("Segoe UI", -12, "bold")).pack(side="left", fill="x", expand=True)
        if active_choice(values, key, first) and extra:
            self._button(row, "…", lambda: self._edit_param(name, form, values, kind),
                         wrap=20).pack(side="right", padx=(2, 0))
        items = [(opt, opt, values.get(key) == opt) for opt in first["options"]]
        self._button_grid(items, lambda opt, active: self._click_param(name, form, key, opt, active, None, kind))

    def _click_param(self, name: str, form: Dict[str, Any], key: str, value: str,
                     active: bool, var: Any = None, kind: str = "exam") -> None:
        if var is not None:
            var.set(active)
        if active:
            self._change(name, {}, kind)
            return
        values = self._values(name, kind)
        values[key] = value
        if len(form.get("fields") or []) > 1:
            self._edit_param(name, form, values, kind)
        else:
            self._change(name, values, kind)

    def _edit_param(self, name: str, form: Dict[str, Any], values: Dict[str, str],
                    kind: str = "exam") -> None:
        def on_apply(final: Dict[str, str]) -> bool:
            if kind == "classification":
                return self.panel.change_classification(self.section, name, final)
            return self.panel.change_parameter(self.section, name, final)

        edit_details(self.app, name, form, dict(values), on_apply)

    def _open_incomplete(self) -> None:
        if self._dialog is not None and self._dialog.winfo_exists():
            self._dialog.lift()
            return
        prev = incomplete_values(self._params())
        win = self._dialog = tk.Toplevel(self.winfo_toplevel())
        win.title("Неполный осмотр")
        win.configure(bg=WHITE)
        win.resizable(False, False)
        win.transient(self.winfo_toplevel())
        level = tk.StringVar(win, value=prev.get("level") or "до ")
        reason = tk.StringVar(win, value=prev.get("reason") or "")
        tk.Label(win, text="До какого отдела", bg=WHITE, fg=NAVY,
                 font=("Segoe UI", -13, "bold")).pack(anchor="w", padx=12, pady=(10, 2))
        combo = ttk.Combobox(win, textvariable=level, font=("Segoe UI", -13), width=34,
                             values=["до " + x for x in GENITIVE])
        combo.pack(fill="x", padx=12)
        combo.icursor("end")
        tk.Label(win, text="Причина", bg=WHITE, fg=NAVY,
                 font=("Segoe UI", -13, "bold")).pack(anchor="w", padx=12, pady=(8, 2))
        entry = ttk.Entry(win, textvariable=reason, font=("Segoe UI", -13), width=34)
        entry.pack(fill="x", padx=12)
        error = tk.Label(win, text="", bg=WHITE, fg="#ad3029", font=("Segoe UI", -12), anchor="w")
        error.pack(fill="x", padx=12, pady=(4, 0))
        foot = tk.Frame(win, bg=WHITE)
        foot.pack(fill="x", padx=12, pady=10)

        def ok(_event: Any = None) -> None:
            lvl, rsn = level.get().strip(), reason.get().strip()
            if not lvl or not rsn or lvl.casefold() in ("до", "до."):
                error.configure(text="Укажите отдел и причину.")
                return
            if lvl.casefold().startswith("до "):
                lvl = lvl[3:].strip()
            if self.panel.change_parameter(self.section, "__incomplete__", {"level": lvl, "reason": rsn}):
                win.destroy()

        tk.Button(foot, text="Отмена", command=win.destroy, font=("Segoe UI", -13), bd=0,
                  relief="flat", bg=LIGHT, fg=NAVY, padx=10, pady=4,
                  highlightthickness=0).pack(side="right", padx=(6, 0))
        tk.Button(foot, text="ОК", command=ok, font=("Segoe UI", -13, "bold"), bd=0,
                  relief="flat", bg=TEAL, fg=WHITE, padx=12, pady=4,
                  highlightthickness=0).pack(side="right")
        win.bind("<Escape>", lambda _e: win.destroy())
        win.bind("<Return>", ok)
        win.update_idletasks()
        win.geometry("+%d+%d" % (max(0, (win.winfo_screenwidth() - win.winfo_reqwidth()) // 2),
                                  max(0, (win.winfo_screenheight() - win.winfo_reqheight() - 60) // 2)))
        win.grab_set()
        combo.focus_set()


def active_choice(values: Dict[str, str], key: str, field: Dict[str, Any]) -> bool:
    """Есть ли выбранное значение первого поля выбора."""
    return values.get(key, "") in (field.get("options") or ())

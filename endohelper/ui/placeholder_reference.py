import tkinter as tk
from tkinter import ttk
from typing import List

from endohelper.core.services.profile_service import iter_profiles

_COMMON_DOCUMENT_FIELDS = (
    "PatientName",
    "BirthDate",
    "PatientAddress",
    "Address",
    "Department",
    "ProtocolNum",
    "DeviceNum",
    "DoctorName",
    "NurseName",
    "Date",
)
_SECTION_DOCUMENT_FIELDS = (
    "EsophagusText",
    "StomachText",
    "DuodenumText",
    "ConclusionText",
)
_OPERATION_DOCUMENT_FIELDS = (
    "OperationProtocolNum",
    "StudyNum",
    "OperationStartDateTime",
    "OperationEndDateTime",
    "OperationDuration",
    "OperationCode",
    "OperationName",
    "OperationMainDisease",
    "OperationDescription",
    "OperationCourse",
    "OperationMedicalDevices",
    "AnesthesiologistName",
    "AssistantName",
)


def _flatten_aliases(raw_aliases) -> List[str]:
    if isinstance(raw_aliases, (tuple, list, set)):
        return [str(item).strip() for item in raw_aliases if str(item or "").strip()]
    value = str(raw_aliases or "").strip()
    return [value] if value else []


def _profile_alias_lines() -> List[str]:
    lines: List[str] = []
    for spec in iter_profiles():
        aliases: List[str] = []
        seen = set()
        for raw_aliases in dict(getattr(spec, "section_placeholders", {}) or {}).values():
            for alias in _flatten_aliases(raw_aliases):
                if alias in seen:
                    continue
                seen.add(alias)
                aliases.append(alias)
        if aliases:
            lines.append(f"- {spec.button_label}: {', '.join(aliases)}.")
    return lines


def build_placeholder_reference_text(profile_label: str = "") -> str:
    active_profile_line = f"Текущий профиль: {profile_label}.\n\n" if profile_label else ""
    profile_alias_lines = "\n".join(_profile_alias_lines())
    if profile_alias_lines:
        profile_alias_lines = f"- Алиасы по профилям:\n{profile_alias_lines}\n"

    return (
        "Плейсхолдеры EndoHelper\n"
        "\n"
        f"{active_profile_line}"
        "1) Шаблоны документов Word/ODT\n"
        "- Поддерживаемые синтаксисы: {{FieldName}} и [[FieldName]].\n"
        f"- Общие поля: {', '.join(_COMMON_DOCUMENT_FIELDS)}.\n"
        "- Адрес пациента: PatientAddress или Address.\n"
        f"- Тексты секций и заключение: {', '.join(_SECTION_DOCUMENT_FIELDS)}.\n"
        "- Для согласия обычно используются: PatientName, BirthDate, PatientAddress, Address.\n"
        f"{profile_alias_lines}"
        f"- Поля режима операции: {', '.join(_OPERATION_DOCUMENT_FIELDS)}.\n"
        "- Пример: {{PatientName}}   {{Date}}   {{ConclusionText}}\n"
        "\n"
        "2) TXT-шаблоны и модули протоколов\n"
        "- Переменные в текстовых шаблонах секций и patch-текстах: [VAR_NAME] или {VAR_NAME}.\n"
        "- Имя переменной может содержать буквы, цифры и подчёркивания; первый символ - буква или _.\n"
        "- Динамические параметры модулей: [cm], [cm1], [cm2], ... и [txt], [txt1], [txt2], ...\n"
        "- Аналоги в фигурных скобках тоже поддерживаются: {cm}, {txt1}, ...\n"
        "- Эти параметры работают в названии модуля, пункте заключения и значениях patch-операций.\n"
        "- Пример: Полип [cm] см, тип [txt].\n"
    )


def show_placeholder_reference_window(master, profile_label: str = "") -> tk.Toplevel:
    attr_name = "_placeholder_reference_window"
    existing = getattr(master, attr_name, None)
    if existing is not None:
        try:
            if existing.winfo_exists():
                existing.deiconify()
                existing.lift()
                existing.focus_set()
                return existing
        except Exception:
            pass

    try:
        setattr(master, attr_name, None)
    except Exception:
        pass

    win = tk.Toplevel(master)
    try:
        setattr(master, attr_name, win)
    except Exception:
        pass

    def _on_close() -> None:
        try:
            setattr(master, attr_name, None)
        except Exception:
            pass
        try:
            win.destroy()
        except Exception:
            pass

    win.title("Плейсхолдеры")
    win.geometry("920x620")
    win.minsize(720, 460)
    try:
        win.transient(master)
    except Exception:
        pass
    win.protocol("WM_DELETE_WINDOW", _on_close)

    root = ttk.Frame(win)
    root.pack(fill="both", expand=True, padx=12, pady=12)

    ttk.Label(
        root,
        text="Справка по плейсхолдерам для шаблонов документов, txt-шаблонов и модулей.",
        foreground="#444",
    ).pack(anchor="w")

    body = ttk.Frame(root)
    body.pack(fill="both", expand=True, pady=(8, 10))

    txt = tk.Text(body, wrap="word")
    scr = ttk.Scrollbar(body, orient="vertical", command=txt.yview)
    txt.configure(yscrollcommand=scr.set)
    txt.pack(side="left", fill="both", expand=True)
    scr.pack(side="right", fill="y")

    txt.insert("1.0", build_placeholder_reference_text(profile_label=str(profile_label or "").strip()))
    txt.configure(state="disabled")

    footer = ttk.Frame(root)
    footer.pack(fill="x")
    ttk.Button(footer, text="Закрыть", command=_on_close).pack(side="right")

    try:
        txt.focus_set()
        txt.mark_set("insert", "1.0")
        txt.see("1.0")
    except Exception:
        pass
    return win

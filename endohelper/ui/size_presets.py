"""Компактные кнопки быстрых размеров в сантиметрах."""
import re
import tkinter as tk
from typing import Optional, Tuple

from endohelper.ui.compact_dialogs import NAVY

SIZE_PRESETS: Tuple[str, ...] = ("0,2", "0,3", "0,5", "1,0")
_CM_LABEL = re.compile(r"\b(?:см|сантиметр[а-я]*)\b(?!\s*[/²³])", re.IGNORECASE)
_OTHER_UNITS = re.compile(r"\b(?:мм|миллиметр[а-я]*)\b|\bсм\s*(?:[²³23/]|\^)", re.IGNORECASE)


def is_size_cm_field(key: str, label: str, ftype: str = "number") -> bool:
    """Явные единицы в подписи приоритетнее ключа поля."""
    if ftype != "number" or _OTHER_UNITS.search(label):
        return False
    return key.casefold() == "cm" or bool(_CM_LABEL.search(label))


def preset_row(parent: tk.Misc, variable: tk.StringVar,
               background: Optional[str] = None) -> tk.Frame:
    """Создаёт ряд кнопок, которые только записывают значение в StringVar."""
    row = tk.Frame(parent, bg=background) if background else tk.Frame(parent)
    for value in SIZE_PRESETS:
        tk.Button(row, text=value, command=lambda v=value: variable.set(v),
                  font=("Segoe UI", -13, "bold"), bg="#e6f0f3", fg=NAVY,
                  activebackground="#c9e2e6", activeforeground=NAVY,
                  relief="flat", bd=0, highlightthickness=0,
                  padx=9, pady=3, cursor="hand2").pack(side="left", padx=(0, 3))
    return row

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from endohelper.core.services.update_service import resolve_installation_dir


@dataclass(frozen=True)
class UpdaterManualSelection:
    app_dir: str
    bundle_path: str


def _normalize_path(value: str) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    return os.path.abspath(text)


def _resolve_initial_dir(value: str, *, is_file: bool) -> str:
    normalized = _normalize_path(value)
    if is_file:
        if normalized and os.path.isfile(normalized):
            return os.path.dirname(normalized)
        parent = os.path.dirname(normalized) if normalized else ""
        if parent and os.path.isdir(parent):
            return parent
    else:
        if normalized and os.path.isdir(normalized):
            return normalized
        parent = os.path.dirname(normalized) if normalized else ""
        if parent and os.path.isdir(parent):
            return parent
    return os.getcwd()


def prompt_updater_manual_selection(
    initial_app_dir: str = "",
    initial_bundle_path: str = "",
) -> Optional[UpdaterManualSelection]:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    result = {"selection": None}
    root = tk.Tk()
    root.title("EndoHelper update")
    root.geometry("760x220")
    root.minsize(760, 220)
    root.resizable(True, False)
    try:
        root.attributes("-topmost", True)
    except Exception:
        pass

    app_var = tk.StringVar(value=_normalize_path(initial_app_dir))
    bundle_var = tk.StringVar(value=_normalize_path(initial_bundle_path))
    hint_var = tk.StringVar(
        value="Укажите папку установленного EndoHelper и zip-пакет обновления."
    )

    frame = ttk.Frame(root, padding=12)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(1, weight=1)

    ttk.Label(
        frame,
        textvariable=hint_var,
        wraplength=700,
        justify="left",
    ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 12))

    ttk.Label(frame, text="Папка EndoHelper").grid(row=1, column=0, sticky="w")
    app_entry = ttk.Entry(frame, textvariable=app_var)
    app_entry.grid(row=1, column=1, sticky="ew", padx=(8, 8))

    ttk.Label(frame, text="Файл обновления").grid(row=2, column=0, sticky="w", pady=(12, 0))
    bundle_entry = ttk.Entry(frame, textvariable=bundle_var)
    bundle_entry.grid(row=2, column=1, sticky="ew", padx=(8, 8), pady=(12, 0))

    def _pick_app_dir() -> None:
        selected = filedialog.askdirectory(
            parent=root,
            title="Выберите папку установленного EndoHelper",
            initialdir=_resolve_initial_dir(app_var.get(), is_file=False),
            mustexist=True,
        )
        if selected:
            app_var.set(_normalize_path(selected))

    def _pick_bundle_path() -> None:
        selected = filedialog.askopenfilename(
            parent=root,
            title="Выберите zip-пакет обновления",
            initialdir=_resolve_initial_dir(bundle_var.get(), is_file=True),
            filetypes=[("Zip archives", "*.zip"), ("All files", "*.*")],
        )
        if selected:
            bundle_var.set(_normalize_path(selected))

    def _cancel() -> None:
        root.destroy()

    def _apply() -> None:
        raw_app_dir = _normalize_path(app_var.get())
        resolved_app_dir = resolve_installation_dir(
            explicit_app_dir=raw_app_dir,
            current_process_dir="",
            working_dir="",
        )
        if not resolved_app_dir:
            messagebox.showerror(
                "EndoHelper update",
                "Выберите папку установленного EndoHelper. В каталоге должен быть EndoHelper.exe.",
                parent=root,
            )
            return

        raw_bundle_path = _normalize_path(bundle_var.get())
        if not raw_bundle_path:
            messagebox.showerror(
                "EndoHelper update",
                "Выберите zip-пакет обновления.",
                parent=root,
            )
            return
        if not os.path.isfile(raw_bundle_path):
            messagebox.showerror(
                "EndoHelper update",
                "Указанный файл обновления не найден.",
                parent=root,
            )
            return

        result["selection"] = UpdaterManualSelection(
            app_dir=resolved_app_dir,
            bundle_path=raw_bundle_path,
        )
        root.destroy()

    ttk.Button(frame, text="Изменить...", command=_pick_app_dir).grid(row=1, column=2, sticky="ew")
    ttk.Button(frame, text="Изменить...", command=_pick_bundle_path).grid(
        row=2,
        column=2,
        sticky="ew",
        pady=(12, 0),
    )

    footer = ttk.Frame(frame)
    footer.grid(row=3, column=0, columnspan=3, sticky="e", pady=(18, 0))
    ttk.Button(footer, text="Отмена", command=_cancel).pack(side="right")
    ttk.Button(footer, text="Применить", command=_apply).pack(side="right", padx=(0, 8))

    root.protocol("WM_DELETE_WINDOW", _cancel)
    app_entry.focus_set()
    root.mainloop()
    return result["selection"]

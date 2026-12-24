import tkinter as tk
from tkinter import ttk

from endohelper.ui.help_manual import build_settings_help_text


def show_help_manual_window(master, profile_label: str = "") -> tk.Toplevel:
    attr_name = "_help_manual_window"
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

    win.title("\u041f\u043e\u043c\u043e\u0449\u044c")
    win.geometry("980x680")
    win.minsize(760, 500)
    try:
        win.transient(master)
    except Exception:
        pass
    win.protocol("WM_DELETE_WINDOW", _on_close)

    root = ttk.Frame(win)
    root.pack(fill="both", expand=True, padx=12, pady=12)

    ttk.Label(
        root,
        text=(
            "\u0421\u043f\u0440\u0430\u0432\u043a\u0430 EndoHelper: "
            "\u0432\u043e\u0437\u043c\u043e\u0436\u043d\u043e\u0441\u0442\u0438, "
            "\u043f\u043b\u0435\u0439\u0441\u0445\u043e\u043b\u0434\u0435\u0440\u044b "
            "\u0438 \u0433\u043e\u0440\u044f\u0447\u0438\u0435 \u043a\u043b\u0430\u0432\u0438\u0448\u0438."
        ),
        foreground="#444",
    ).pack(anchor="w")

    body = ttk.Frame(root)
    body.pack(fill="both", expand=True, pady=(8, 10))

    txt = tk.Text(body, wrap="word")
    scr = ttk.Scrollbar(body, orient="vertical", command=txt.yview)
    txt.configure(yscrollcommand=scr.set)
    txt.pack(side="left", fill="both", expand=True)
    scr.pack(side="right", fill="y")

    txt.insert("1.0", build_settings_help_text(profile_label=str(profile_label or "").strip()))
    txt.configure(state="disabled")

    footer = ttk.Frame(root)
    footer.pack(fill="x")
    ttk.Button(footer, text="\u0417\u0430\u043a\u0440\u044b\u0442\u044c", command=_on_close).pack(side="right")

    try:
        txt.focus_set()
        txt.mark_set("insert", "1.0")
        txt.see("1.0")
    except Exception:
        pass
    return win

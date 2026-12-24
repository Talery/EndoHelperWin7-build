import tkinter as tk
from tkinter import ttk


def _bind_text_widget_shortcuts(widget: tk.Misc) -> None:
    from endohelper.ui.text_shortcuts_bind import bind_text_widget_shortcuts

    bind_text_widget_shortcuts(widget)


def install_text_shortcuts(root: tk.Misc) -> None:
    from endohelper.ui.text_shortcuts_install import install_text_shortcuts as _install_text_shortcuts_impl

    _install_text_shortcuts_impl(root)


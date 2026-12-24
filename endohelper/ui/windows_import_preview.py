import tkinter as tk
from endohelper.core.services.bundle_import import (
    BundleImportPreview,
    IMPORT_SCOPE_DOC_ASSETS,
    IMPORT_SCOPE_REPLACEMENTS,
    IMPORT_SCOPE_SETTINGS,
    IMPORT_SCOPE_TEXTS,
)
from endohelper.ui.windows_import_preview_actions import ImportPreviewActionsMixin
from endohelper.ui.windows_import_preview_rows import ImportPreviewRowsMixin
from endohelper.ui.windows_import_preview_ui import ImportPreviewUIMixin
from endohelper.ui.windows_import_preview_view import ImportPreviewViewMixin


class ImportPreviewWindow(
    ImportPreviewActionsMixin,
    ImportPreviewUIMixin,
    ImportPreviewViewMixin,
    ImportPreviewRowsMixin,
    tk.Toplevel,
):
    _ACTION_LABELS = {
        "add": "+",
        "update": "~",
        "remove": "-",
    }
    _SCOPE_LABELS = {
        IMPORT_SCOPE_SETTINGS: "settings",
        IMPORT_SCOPE_REPLACEMENTS: "replacements",
        IMPORT_SCOPE_TEXTS: "texts",
        IMPORT_SCOPE_DOC_ASSETS: "doc",
    }

    def __init__(self, master, preview: BundleImportPreview):
        super().__init__(master)
        self.preview = preview
        self._confirmed = False

        self._scope_vars = {
            IMPORT_SCOPE_SETTINGS: tk.BooleanVar(value=True),
            IMPORT_SCOPE_REPLACEMENTS: tk.BooleanVar(value=True),
            IMPORT_SCOPE_TEXTS: tk.BooleanVar(value=True),
            IMPORT_SCOPE_DOC_ASSETS: tk.BooleanVar(value=True),
        }
        self._summary_var = tk.StringVar(value="")

        self.title("Предпросмотр импорта")
        self.geometry("1120x680")
        self.minsize(920, 560)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)

        self._build_ui()
        self._fill_rows()



import os
import tkinter as tk
from tkinter import ttk
from typing import Iterable, Optional, Set, Tuple

from endohelper.ui.app_utils import normalize_path


class EditorBaseWindow(tk.Toplevel):
    """Base shell for protocol editor windows."""
    LIVE_PREVIEW_ENABLED = False
    EDITOR_PANE_MIN_HEIGHT = 560
    PREVIEW_PANE_MIN_HEIGHT = 140
    PREVIEW_PANE_DEFAULT_HEIGHT = 180

    def __init__(self, master, texts_dir: str, on_saved=None, log=None):
        super().__init__(master)
        self.texts_dir = normalize_path(texts_dir)
        self.on_saved = on_saved
        self.log = log

        self._dirty_tabs: Set[str] = set()
        self._preview_refresh_job: Optional[str] = None
        self._preview_title_var = tk.StringVar(value="Live Preview")
        self._preview_info_var = tk.StringVar(value="")

        self._build_shell()

    def _build_shell(self):
        self._compact_dialog = bool(getattr(self.master, "_compact", None))
        if self._compact_dialog:
            from endohelper.ui.compact_dialogs import editor_shell

            return editor_shell(self)
        self.title("EndoHelper - Protocol Editor")
        self.geometry("980x720")
        self.minsize(980, 760)

        top = ttk.Frame(self)
        top.pack(fill="x", padx=12, pady=(10, 6))

        ttk.Label(top, text="Protocol texts folder:").pack(side="left")
        ttk.Label(top, text=self.texts_dir, foreground="#444").pack(side="left", padx=8)

        self.toolbar_frame = ttk.Frame(self)
        self.toolbar_frame.pack(fill="x", padx=12, pady=(0, 8))

        editor_frame = ttk.Frame(self)
        editor_frame.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        if self.LIVE_PREVIEW_ENABLED:
            workspace = tk.PanedWindow(
                self,
                orient="vertical",
                sashwidth=6,
                bd=0,
                relief="flat",
            )
            workspace.pack(fill="both", expand=True, padx=12, pady=(0, 10))
            editor_frame.pack_forget()
            workspace.add(
                editor_frame,
                minsize=self.EDITOR_PANE_MIN_HEIGHT,
                stretch="always",
            )
            preview_frame = ttk.Frame(workspace)
            workspace.add(
                preview_frame,
                minsize=self.PREVIEW_PANE_MIN_HEIGHT,
                stretch="never",
            )
            self._workspace = workspace
            self.after_idle(self._set_initial_workspace_sash)
            self._build_preview_panel(preview_frame)
        else:
            self._workspace = None
            try:
                if self.log:
                    self.log.log_info("[FIX] Live Preview временно отключен.")
            except Exception:
                pass

        self.nb = ttk.Notebook(editor_frame)
        self.nb.pack(fill="both", expand=True)

        self.status = ttk.Label(self, text="", foreground="#444")
        self.status.pack(fill="x", padx=12, pady=(0, 6))

        self._dirty_label = ttk.Label(self, text="", foreground="#b36b00")
        self._dirty_label.pack(fill="x", padx=12, pady=(0, 10))

        self.update_dirty_status()

    def _set_initial_workspace_sash(self):
        workspace = getattr(self, "_workspace", None)
        if workspace is None:
            return
        try:
            total_h = int(workspace.winfo_height())
        except Exception:
            return
        if total_h <= 0:
            return
        preview_h = max(
            self.PREVIEW_PANE_MIN_HEIGHT,
            min(self.PREVIEW_PANE_DEFAULT_HEIGHT, total_h - self.EDITOR_PANE_MIN_HEIGHT),
        )
        sash_y = max(self.EDITOR_PANE_MIN_HEIGHT, total_h - preview_h)
        try:
            workspace.sash_place(0, 0, sash_y)
        except Exception:
            pass

    def _build_preview_panel(self, parent: ttk.Frame):
        frame = ttk.LabelFrame(parent, text="Live Preview")
        frame.pack(fill="both", expand=True)

        top = ttk.Frame(frame)
        top.pack(fill="x", padx=10, pady=(10, 6))
        ttk.Label(top, textvariable=self._preview_title_var).pack(anchor="w")
        ttk.Label(top, textvariable=self._preview_info_var, foreground="#666").pack(anchor="w", pady=(2, 0))

        body = ttk.Frame(frame)
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        text_box = ttk.Frame(body)
        text_box.pack(side="left", fill="both", expand=True)

        self.preview_text = tk.Text(text_box, wrap="word", undo=False, height=6)
        text_scroll = ttk.Scrollbar(text_box, orient="vertical", command=self.preview_text.yview)
        self.preview_text.configure(yscrollcommand=text_scroll.set)
        try:
            from endohelper.ui.app_utils import _bind_text_widget_shortcuts

            _bind_text_widget_shortcuts(self.preview_text)
        except Exception:
            pass
        self.preview_text.tag_configure("missing", background="#ffe6e6", foreground="#8b0000")
        self.preview_text.pack(side="left", fill="both", expand=True)
        text_scroll.pack(side="right", fill="y")
        self.preview_text.configure(state="disabled")

        missing_box = ttk.LabelFrame(body, text="Missing Placeholders", width=260)
        missing_box.pack(side="left", fill="y", expand=False, padx=(10, 0))
        missing_box.pack_propagate(False)
        self.preview_missing_list = tk.Listbox(missing_box, height=5, exportselection=False)
        missing_scroll = ttk.Scrollbar(missing_box, orient="vertical", command=self.preview_missing_list.yview)
        self.preview_missing_list.configure(yscrollcommand=missing_scroll.set)
        self.preview_missing_list.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        missing_scroll.pack(side="right", fill="y", padx=(6, 8), pady=8)

    @staticmethod
    def _tk_index_from_offset(text: str, offset: int) -> str:
        safe_offset = max(0, min(int(offset), len(text)))
        prefix = text[:safe_offset]
        line = prefix.count("\n") + 1
        col = len(prefix.rsplit("\n", 1)[-1])
        return f"{line}.{col}"

    def set_preview_content(
        self,
        title: str,
        text: str,
        missing_keys: Iterable[str] = (),
        missing_spans: Iterable[Tuple[int, int]] = (),
        info: str = "",
    ) -> None:
        preview_text = getattr(self, "preview_text", None)
        missing_list = getattr(self, "preview_missing_list", None)
        if preview_text is None or missing_list is None:
            return

        body = str(text or "")
        misses = [str(item or "").strip() for item in (missing_keys or ()) if str(item or "").strip()]

        self._preview_title_var.set(str(title or "Live Preview"))
        self._preview_info_var.set(str(info or ""))

        preview_text.configure(state="normal")
        preview_text.delete("1.0", "end")
        preview_text.insert("1.0", body)
        preview_text.tag_remove("missing", "1.0", "end")
        for start, end in list(missing_spans or ()):  # nosec - UI spans only
            try:
                s_idx = self._tk_index_from_offset(body, int(start))
                e_idx = self._tk_index_from_offset(body, int(end))
                preview_text.tag_add("missing", s_idx, e_idx)
            except Exception:
                continue
        preview_text.configure(state="disabled")

        missing_list.delete(0, "end")
        for key in misses:
            missing_list.insert("end", key)
        if not misses:
            missing_list.insert("end", "(none)")

    def schedule_preview_refresh(self, delay_ms: int = 120) -> None:
        if not self.LIVE_PREVIEW_ENABLED:
            return
        job = getattr(self, "_preview_refresh_job", None)
        if job:
            try:
                self.after_cancel(job)
            except Exception:
                pass
            self._preview_refresh_job = None

        callback = getattr(self, "refresh_live_preview", None)
        if not callable(callback):
            return

        if delay_ms <= 0:
            try:
                callback()
            except Exception:
                pass
            return

        def _flush():
            self._preview_refresh_job = None
            try:
                callback()
            except Exception:
                pass

        try:
            self._preview_refresh_job = self.after(delay_ms, _flush)
        except Exception:
            try:
                callback()
            except Exception:
                pass

    def _set_status(self, msg: str, ok: bool = True):
        self._last_status_ok = ok
        self.status.configure(text=msg, foreground=("green" if ok else "red"))
        if self.log:
            (self.log.log_ok if ok else self.log.log_err)(msg)

    def _path(self, filename: str) -> str:
        return os.path.join(self.texts_dir, filename)

    def _notify_saved(self):
        if callable(self.on_saved):
            try:
                self.on_saved()
            except Exception:
                pass

    def mark_dirty(self, tab_id: str):
        self._dirty_tabs.add(tab_id)
        self.update_dirty_status()
        self.schedule_preview_refresh()

    def clear_dirty(self, tab_id: str):
        if tab_id in self._dirty_tabs:
            self._dirty_tabs.remove(tab_id)
        self.update_dirty_status()

    def update_dirty_status(self):
        if self._dirty_tabs:
            tabs = ", ".join(sorted(self._dirty_tabs))
            prefix = "Не сохранено" if getattr(self, "_compact_dialog", False) else "Unsaved changes"
            self._dirty_label.configure(text=f"{prefix}: {tabs}")
        else:
            self._dirty_label.configure(text="")

    def save_all(self):
        ok = True
        compact = getattr(self, "_compact_dialog", False)
        for tab in getattr(self, "_tabs", []):
            try:
                self._last_status_ok = True
                tab.save_file()
                if compact and not self._last_status_ok:
                    self.nb.select(tab.frame)
                    return
            except Exception as e:
                ok = False
                if compact:
                    self.nb.select(tab.frame)
                    self._set_status(f"Ошибка при сохранении вкладки «{tab.TAB_ID}» — {e}", ok=False)
                    return
                self._set_status(f"Save All error: {e}", ok=False)

        if ok:
            self._set_status("Изменения сохранены." if compact else "All changes saved.", ok=True)
            self._notify_saved()

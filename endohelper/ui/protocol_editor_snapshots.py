import tkinter as tk
from tkinter import messagebox, ttk

from endohelper.ui.protocol_editor_snapshots_capture import ProtocolEditorSnapshotsCaptureMixin
from endohelper.ui.protocol_editor_snapshots_files import ProtocolEditorSnapshotsFilesMixin


class ProtocolEditorSnapshotsMixin(
    ProtocolEditorSnapshotsCaptureMixin,
    ProtocolEditorSnapshotsFilesMixin,
):

    def _snapshot_label(self, snapshot: dict, index: int) -> str:
        stamp = str(snapshot.get("created_at", "") or "")
        note = str(snapshot.get("note", "") or "")
        files = snapshot.get("files", {})
        files_count = len(files) if isinstance(files, dict) else 0
        title = note or "Снимок"
        return f"{index + 1}. {stamp} | {title} | файлов: {files_count}"

    def _create_snapshot_manual(self):
        snapshot = self._push_snapshot("Ручной снимок")
        self._set_status(
            f"Снимок сохранён ({len(snapshot.get('files', {}) or {})} файлов).",
            ok=True,
        )

    def _restore_snapshot(self, snapshot_index: int, ask_confirm: bool = True) -> bool:
        if snapshot_index < 0 or snapshot_index >= len(self._snapshots):
            return False

        snapshot = self._snapshots[snapshot_index]
        files = snapshot.get("files", {})
        if not isinstance(files, dict) or not files:
            self._set_status("Снимок пуст, восстановление невозможно.", ok=False)
            return False

        if ask_confirm:
            answer = messagebox.askyesno(
                "История снимков",
                "Восстановить выбранный снимок? Текущие несохранённые правки будут перезаписаны.",
                parent=self,
            )
            if not answer:
                return False

        for path, content in files.items():
            self._write_text_file(str(path), str(content or ""))

        try:
            self.templates_tab.load_file()
        except Exception:
            pass
        try:
            self.modules_tab.load_file()
        except Exception:
            pass
        try:
            self.defaults_tab.load_file()
        except Exception:
            pass
        try:
            self.replacements_tab.load_file()
        except Exception:
            pass

        self.refresh_variable_hints()
        self.schedule_preview_refresh(delay_ms=0)
        self._set_status("Снимок восстановлен.", ok=True)
        return True

    def _open_snapshots_window(self):
        if not self._snapshots:
            self._set_status("Снимков пока нет.", ok=False)
            return

        win = tk.Toplevel(self)
        win.title("История снимков")
        win.geometry("720x360")
        win.minsize(620, 300)
        win.transient(self)

        body = ttk.Frame(win)
        body.pack(fill="both", expand=True, padx=12, pady=12)

        listbox = tk.Listbox(body, exportselection=False)
        ysb = ttk.Scrollbar(body, orient="vertical", command=listbox.yview)
        listbox.configure(yscrollcommand=ysb.set)

        listbox.pack(side="left", fill="both", expand=True)
        ysb.pack(side="right", fill="y")

        footer = ttk.Frame(win)
        footer.pack(fill="x", padx=12, pady=(0, 12))

        def _display_indexes():
            return list(reversed(range(len(self._snapshots))))

        def _refresh_list():
            listbox.delete(0, "end")
            indexes = _display_indexes()
            for pos, idx in enumerate(indexes):
                listbox.insert("end", self._snapshot_label(self._snapshots[idx], pos))
            if indexes:
                listbox.selection_set(0)

        def _selected_snapshot_index() -> int:
            selected = listbox.curselection()
            if not selected:
                return -1
            display_pos = int(selected[0])
            indexes = _display_indexes()
            if display_pos < 0 or display_pos >= len(indexes):
                return -1
            return indexes[display_pos]

        def _restore_selected():
            idx = _selected_snapshot_index()
            if idx < 0:
                return
            restored = self._restore_snapshot(idx, ask_confirm=True)
            if restored:
                win.destroy()

        def _delete_selected():
            idx = _selected_snapshot_index()
            if idx < 0:
                return
            answer = messagebox.askyesno("История снимков", "Удалить выбранный снимок?", parent=win)
            if not answer:
                return
            del self._snapshots[idx]
            if not self._snapshots:
                win.destroy()
                self._set_status("Все снимки удалены.", ok=True)
                return
            _refresh_list()

        ttk.Button(footer, text="Восстановить", command=_restore_selected).pack(side="right")
        ttk.Button(footer, text="Удалить", command=_delete_selected).pack(side="right", padx=(0, 8))
        ttk.Button(footer, text="Закрыть", command=win.destroy).pack(side="right", padx=(0, 8))

        _refresh_list()
        listbox.bind("<Double-1>", lambda _e: _restore_selected())

        try:
            win.grab_set()
        except Exception:
            pass

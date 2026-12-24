import os
from datetime import datetime

from endohelper.ui.editors.constants import DEFAULTS_FILE


class ProtocolEditorSnapshotsCaptureMixin:
    def _capture_snapshot(self, note: str) -> dict:
        files = {}

        for filename in self._collect_template_file_names():
            path = self._path(filename)
            if os.path.isfile(path):
                files[path] = self._read_text_file(path)

        for filename in self._collect_module_file_names():
            path = self._path(filename)
            if os.path.isfile(path):
                files[path] = self._read_text_file(path)

        defaults_path = self._path(DEFAULTS_FILE)
        if os.path.isfile(defaults_path):
            files[defaults_path] = self._read_text_file(defaults_path)

        replacements_path = str(getattr(self, "replacements_path", "") or "").strip()
        if replacements_path and os.path.isfile(replacements_path):
            files[replacements_path] = self._read_text_file(replacements_path)

        try:
            self.templates_tab.save_current(silent=True)
            selected_template = self.templates_tab._selected_filename()
            template_path = self._path(selected_template)
            files[template_path] = self.templates_tab._format_txt()
        except Exception:
            pass

        try:
            self.modules_tab.save_current(silent=True)
            selected_module = self.modules_tab._selected_filename()
            module_path = self._path(selected_module)
            files[module_path] = self._json_text(self.modules_tab.mod_data)
        except Exception:
            pass

        try:
            files[defaults_path] = self._json_text(self.defaults_tab.data)
        except Exception:
            pass

        try:
            payload = self.replacements_tab._collect_payload()
            if replacements_path:
                files[replacements_path] = self._json_text(payload)
        except Exception:
            pass

        return {
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "note": str(note or "").strip(),
            "files": files,
        }

    def _push_snapshot(self, note: str) -> dict:
        snapshot = self._capture_snapshot(note)
        self._snapshots.append(snapshot)
        if len(self._snapshots) > self._snapshot_limit:
            self._snapshots = self._snapshots[-self._snapshot_limit :]
        return snapshot

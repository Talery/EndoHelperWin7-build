import json
import os
from typing import List


class ProtocolEditorSnapshotsFilesMixin:
    @staticmethod
    def _read_text_file(path: str) -> str:
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception:
            return ""

    @staticmethod
    def _write_text_file(path: str, content: str) -> None:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

    @staticmethod
    def _json_text(payload: object) -> str:
        return json.dumps(payload or {}, ensure_ascii=False, indent=2) + "\n"

    def _collect_template_file_names(self) -> List[str]:
        names = []
        for filename in self.get_template_files():
            value = str(filename or "").strip()
            if value and value not in names:
                names.append(value)
        return names

    def _collect_module_file_names(self) -> List[str]:
        names = []
        for _label, filename in self.get_module_file_options():
            value = str(filename or "").strip()
            if value and value not in names:
                names.append(value)
        return names

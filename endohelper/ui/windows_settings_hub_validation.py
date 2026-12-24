import os
from typing import Optional


class SettingsHubValidationMixin:
    def _set_status(self, key: str, text: str, color: str) -> None:
        label = self._status_labels.get(key)
        if label is None:
            return
        try:
            label.configure(text=text, foreground=color)
        except Exception:
            try:
                label.configure(text=text)
            except Exception:
                pass

    def _validate_file_path(self, key: str, value: str, allowed_exts: Optional[set] = None) -> None:
        path = self._to_text(value)
        if not path:
            self._set_status(key, "не задано", "#666")
            return
        if not os.path.isfile(path):
            self._set_status(key, "нет", "#b00020")
            return
        ext = os.path.splitext(path)[1].lower()
        if allowed_exts and ext not in allowed_exts:
            self._set_status(key, "формат?", "#b36b00")
            return
        self._set_status(key, "ok", "#1a7f37")

    def _validate_dir_path(self, key: str, value: str) -> None:
        path = self._to_text(value)
        if not path:
            self._set_status(key, "не задано", "#666")
            return
        if os.path.isdir(path):
            self._set_status(key, "ok", "#1a7f37")
            return
        self._set_status(key, "нет", "#b00020")

    def _validate_all(self) -> None:
        self._validate_file_path("excel_path", self.excel_path_var.get(), self._EXCEL_EXTS)
        self._validate_file_path("template_path", self.template_path_var.get(), self._TEMPLATE_EXTS)
        self._validate_file_path("consent_template_path", self.consent_template_path_var.get(), self._TEMPLATE_EXTS)
        self._validate_dir_path("texts_dir", self.texts_dir_var.get())
        self._validate_dir_path("default_save_dir", self.default_save_dir_var.get())
        if str(getattr(self, "_mode_kind", "") or "").strip().lower() == "operation":
            items = list(getattr(self, "_operation_table_sources", []) or [])
            bad = 0
            for index, item in enumerate(items):
                path = self._to_text((item or {}).get("excel_path", ""))
                self._validate_file_path(self._operation_source_status_key(index), path, self._EXCEL_EXTS)
                if path and not os.path.isfile(path):
                    bad += 1
            if bad:
                self._search_hint_var.set(f"Таблицы баз операции: {bad} с невалидным путём.")

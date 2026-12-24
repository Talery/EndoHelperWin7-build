from typing import Dict, Optional

from endohelper.core.services.hotkeys_service import normalize_hotkeys_map
from endohelper.core.services.operation_table_sources_service import operation_table_sources_to_payload


class SettingsHubNormalizeMixin:
    @staticmethod
    def _to_text(value: object) -> str:
        return str(value or "").strip()

    @staticmethod
    def _to_bool(value: object) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        if isinstance(value, str):
            raw = value.strip().lower()
            if raw in {"1", "true", "yes", "y", "on"}:
                return True
            if raw in {"0", "false", "no", "n", "off"}:
                return False
        return bool(value)

    def _normalize_values(self, values: Optional[Dict[str, object]]) -> Dict[str, object]:
        raw = values if isinstance(values, dict) else {}
        operation_payload = operation_table_sources_to_payload(
            raw.get("operation_table_sources", []),
            raw.get("operation_default_table_source_id", ""),
        )
        return {
            "excel_path": self._to_text(raw.get("excel_path", "")),
            "sheet_name": self._to_text(raw.get("sheet_name", "")),
            "use_active_sheet": self._to_bool(raw.get("use_active_sheet", False)),
            "template_path": self._to_text(raw.get("template_path", "")),
            "consent_template_path": self._to_text(raw.get("consent_template_path", "")),
            "texts_dir": self._to_text(raw.get("texts_dir", "")),
            "default_save_dir": self._to_text(raw.get("default_save_dir", "")),
            "conclusion_dragdrop_enabled": self._to_bool(raw.get("conclusion_dragdrop_enabled", True)),
            "hotkeys_map": normalize_hotkeys_map(raw.get("hotkeys_map", {})),
            "operation_table_sources": operation_payload["operation_table_sources"],
            "operation_default_table_source_id": operation_payload["operation_default_table_source_id"],
        }

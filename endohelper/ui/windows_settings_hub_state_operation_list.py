from typing import Optional

from endohelper.ui.windows_settings_hub_state_values import SettingsHubStateValuesMixin


class SettingsHubStateOperationListMixin(SettingsHubStateValuesMixin):
    def _current_operation_source_index(self) -> Optional[int]:
        value = getattr(self, "_operation_source_index", None)
        if value is None:
            return 0
        try:
            index = int(value)
        except Exception:
            return 0
        items = list(getattr(self, "_operation_table_sources", []) or [])
        if index < 0 or index >= len(items):
            return 0
        return index

    def _get_operation_source_item(self, index: int) -> dict:
        items = self._normalize_operation_source_slots(getattr(self, "_operation_table_sources", []))
        if index < 0 or index >= len(items):
            raise IndexError(index)
        return dict(items[index])

    def _set_operation_source_item(self, index: int, item: dict) -> None:
        items = self._normalize_operation_source_slots(getattr(self, "_operation_table_sources", []))
        if index < 0 or index >= len(items):
            raise IndexError(index)
        items[index] = dict(item or {})
        self._operation_table_sources = items
        previous_lock = bool(getattr(self, "_trace_lock", False))
        self._trace_lock = True
        try:
            self._sync_operation_source_slots_to_vars()
        finally:
            self._trace_lock = previous_lock

    def _refresh_operation_sources_list(self) -> None:
        self._update_operation_source_sheet_summaries()

    def _select_operation_source(self, index: Optional[int]) -> None:
        self._operation_source_index = 0 if index is None else int(index)

    def _on_operation_source_selected(self, _event=None) -> None:
        return None

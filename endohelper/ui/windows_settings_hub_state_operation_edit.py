import os

from endohelper.core.services.operation_table_sources_service import MAX_OPERATION_TABLE_SOURCES
from endohelper.ui.windows_settings_hub_state_operation_list import (
    SettingsHubStateOperationListMixin,
)


class SettingsHubStateOperationEditMixin(SettingsHubStateOperationListMixin):
    def _stash_selected_operation_source(self) -> None:
        if getattr(self, "_trace_lock", False):
            return
        self._sync_operation_source_slots_from_vars()

    def _add_operation_source(self) -> None:
        hint = getattr(self, "_search_hint_var", None)
        if hint is not None and hasattr(hint, "set"):
            try:
                hint.set(f"Для режима операции используются только {MAX_OPERATION_TABLE_SOURCES} таблицы.")
            except Exception:
                pass

    def _delete_operation_source(self, index=None) -> None:
        if index is None:
            index = self._current_operation_source_index()
        if index is None:
            return
        current = self._get_operation_source_item(int(index))
        current.update(
            {
                "title": self._operation_source_slot_title(int(index)),
                "excel_path": "",
                "sheet_name": "",
                "use_active_sheet": False,
                "column_mapping": {},
                "column_start_cells": {},
            }
        )
        self._set_operation_source_item(int(index), current)
        self._on_values_changed()

    def _mark_operation_source_as_default(self) -> None:
        return None

    def _edit_operation_source_column_mapping(self, index=None) -> None:
        if index is None:
            index = self._current_operation_source_index()
        if index is None:
            return
        self._sync_operation_source_slots_from_vars()
        current = self._get_operation_source_item(int(index))
        try:
            from endohelper.core.services.menu_service import build_column_mapping_dialog_data, resolve_column_mapping_save
            from endohelper.ui.app_utils import get_table_headers
            from endohelper.ui.windows import ColumnMappingWindow
        except Exception:
            return

        data = build_column_mapping_dialog_data(
            table_path=self._to_text(current.get("excel_path", "")),
            sheet_name=self._to_text(current.get("sheet_name", "")),
            use_active_sheet=bool(current.get("use_active_sheet", False)),
            current_mapping=current.get("column_mapping", {}),
            current_cells=current.get("column_start_cells", {}),
            path_exists=os.path.exists,
            get_table_headers=get_table_headers,
        )

        def _on_save(new_map: dict, new_cells: dict = None):
            mapping, cells = resolve_column_mapping_save(
                current_cells=current.get("column_start_cells", {}),
                new_mapping=new_map,
                new_cells=new_cells,
            )
            current["column_mapping"] = mapping
            current["column_start_cells"] = cells
            self._set_operation_source_item(int(index), current)
            self._on_values_changed()

        ColumnMappingWindow(
            self,
            headers=data.headers,
            current_mapping=data.current_mapping,
            current_cells=data.current_cells,
            on_save=_on_save,
        )

from tkinter import messagebox
from typing import Dict

from endohelper.core.services.hotkeys_service import HOTKEY_ACTIONS, format_hotkey_for_ui, normalize_hotkeys_map
from endohelper.core.services.operation_table_sources_service import (
    MAX_OPERATION_TABLE_SOURCES,
    operation_table_sources_to_payload,
)


class SettingsHubStateValuesMixin:
    @staticmethod
    def _operation_source_slot_index_from_id(value: object):
        raw = str(value or "").strip().lower()
        if not raw.startswith("source_"):
            return None
        try:
            index = int(raw.split("_", 1)[1]) - 1
        except Exception:
            return None
        if index < 0 or index >= MAX_OPERATION_TABLE_SOURCES:
            return None
        return index

    @staticmethod
    def _operation_source_slot_id(index: int) -> str:
        return f"source_{int(index) + 1}"

    @staticmethod
    def _operation_source_slot_title(index: int) -> str:
        names = {
            0: "Файл 1",
            1: "Файл 2",
            2: "Файл 3",
        }
        return names.get(int(index), f"Таблица {int(index) + 1}")

    @staticmethod
    def _operation_source_status_key(index: int) -> str:
        return f"operation_source_excel_path_{int(index)}"

    def _normalize_operation_source_slots(self, values) -> list:
        raw_items = [dict(item) for item in list(values or []) if isinstance(item, dict)]
        slots = []
        for index in range(MAX_OPERATION_TABLE_SOURCES):
            slots.append(
                {
                    "id": self._operation_source_slot_id(index),
                    "title": self._operation_source_slot_title(index),
                    "excel_path": "",
                    "sheet_name": "",
                    "use_active_sheet": False,
                    "column_mapping": {},
                    "column_start_cells": {},
                }
            )

        # Сначала займём номерные места, затем разместим импортированные журналы.
        raw_items.sort(key=lambda item: self._operation_source_slot_index_from_id(item.get("id")) is None)
        used_indexes = set()
        next_free_index = 0
        for raw in raw_items:
            target_index = self._operation_source_slot_index_from_id(raw.get("id"))
            if target_index is None or target_index in used_indexes:
                while next_free_index < MAX_OPERATION_TABLE_SOURCES and next_free_index in used_indexes:
                    next_free_index += 1
                if next_free_index >= MAX_OPERATION_TABLE_SOURCES:
                    continue
                target_index = next_free_index
            used_indexes.add(target_index)
            slot_title = self._operation_source_slot_title(target_index)
            slots[target_index] = {
                "id": self._to_text(raw.get("id")) or self._operation_source_slot_id(target_index),
                "title": self._to_text(raw.get("title", "")) or slot_title,
                "excel_path": self._to_text(raw.get("excel_path", "")),
                "sheet_name": self._to_text(raw.get("sheet_name", "")),
                "use_active_sheet": bool(raw.get("use_active_sheet", False)),
                "column_mapping": dict(
                    raw.get("column_mapping", {}) if isinstance(raw.get("column_mapping"), dict) else {}
                ),
                "column_start_cells": dict(
                    raw.get("column_start_cells", {})
                    if isinstance(raw.get("column_start_cells"), dict)
                    else {}
                ),
            }
        return slots

    def _collapse_operation_source_slots(self, items) -> list:
        slots = self._normalize_operation_source_slots(items)
        out = []
        for index, item in enumerate(slots):
            title = self._to_text(item.get("title", ""))
            excel_path = self._to_text(item.get("excel_path", ""))
            sheet_name = self._to_text(item.get("sheet_name", ""))
            use_active = bool(item.get("use_active_sheet", False))
            column_mapping = dict(item.get("column_mapping", {}) if isinstance(item.get("column_mapping"), dict) else {})
            column_cells = dict(
                item.get("column_start_cells", {}) if isinstance(item.get("column_start_cells"), dict) else {}
            )
            if not any(
                (
                    excel_path,
                    sheet_name,
                    use_active,
                    column_mapping,
                    column_cells,
                    title != self._operation_source_slot_title(index),
                )
            ):
                continue
            out.append(
                {
                    "id": item["id"],
                    "title": title or self._operation_source_slot_title(index),
                    "excel_path": excel_path,
                    "sheet_name": sheet_name,
                    "use_active_sheet": use_active,
                    "column_mapping": column_mapping,
                    "column_start_cells": column_cells,
                }
            )
        return out

    def _update_operation_source_sheet_summaries(self) -> None:
        summaries = list(getattr(self, "operation_source_sheet_summary_vars", []) or [])
        items = self._normalize_operation_source_slots(getattr(self, "_operation_table_sources", []))
        for index, item in enumerate(items):
            if index >= len(summaries):
                break
            sheet_name = self._to_text(item.get("sheet_name", ""))
            use_active = bool(item.get("use_active_sheet", False))
            if use_active:
                summaries[index].set("Используется активный лист Excel")
            elif sheet_name:
                summaries[index].set(f"Лист: {sheet_name}")
            else:
                summaries[index].set("Лист не выбран")

    def _sync_operation_source_slots_to_vars(self) -> None:
        items = self._normalize_operation_source_slots(getattr(self, "_operation_table_sources", []))
        self._operation_table_sources = items
        excel_vars = list(getattr(self, "operation_source_excel_vars", []) or [])
        sheet_vars = list(getattr(self, "operation_source_sheet_name_vars", []) or [])
        active_vars = list(getattr(self, "operation_source_use_active_vars", []) or [])
        for index, item in enumerate(items):
            if index < len(excel_vars):
                excel_vars[index].set(self._to_text(item.get("excel_path", "")))
            if index < len(sheet_vars):
                sheet_vars[index].set(self._to_text(item.get("sheet_name", "")))
            if index < len(active_vars):
                active_vars[index].set(bool(item.get("use_active_sheet", False)))
        self._update_operation_source_sheet_summaries()

    def _sync_operation_source_slots_from_vars(self) -> None:
        items = self._normalize_operation_source_slots(getattr(self, "_operation_table_sources", []))
        excel_vars = list(getattr(self, "operation_source_excel_vars", []) or [])
        sheet_vars = list(getattr(self, "operation_source_sheet_name_vars", []) or [])
        active_vars = list(getattr(self, "operation_source_use_active_vars", []) or [])
        for index, item in enumerate(items):
            if index < len(excel_vars):
                item["excel_path"] = self._to_text(excel_vars[index].get())
            if index < len(sheet_vars):
                item["sheet_name"] = self._to_text(sheet_vars[index].get())
            if index < len(active_vars):
                item["use_active_sheet"] = bool(active_vars[index].get())
        self._operation_table_sources = items
        self._update_operation_source_sheet_summaries()

    def _bind_traces(self) -> None:
        tracked_vars = [
            self.excel_path_var,
            self.sheet_name_var,
            self.use_active_sheet_var,
            self.template_path_var,
            self.consent_template_path_var,
            self.texts_dir_var,
            self.default_save_dir_var,
            self.conclusion_dragdrop_enabled_var,
        ]
        tracked_vars.extend(self._hotkey_vars.values())
        tracked_vars.extend(getattr(self, "operation_source_excel_vars", []))
        tracked_vars.extend(getattr(self, "operation_source_sheet_name_vars", []))
        tracked_vars.extend(getattr(self, "operation_source_use_active_vars", []))
        for var in tracked_vars:
            var.trace_add("write", lambda *_: self._on_values_changed())

    def _on_values_changed(self) -> None:
        if self._trace_lock:
            return
        if str(getattr(self, "_mode_kind", "") or "").strip().lower() == "operation":
            self._sync_operation_source_slots_from_vars()
        self._update_sheet_summary()
        self._update_dirty_state()
        if not getattr(self, "_compact_dialog", False):
            self._validate_all()

    def _set_values(self, values: Dict[str, object]) -> None:
        self._trace_lock = True
        try:
            self.excel_path_var.set(self._to_text(values.get("excel_path", "")))
            self.sheet_name_var.set(self._to_text(values.get("sheet_name", "")))
            self.use_active_sheet_var.set(self._to_bool(values.get("use_active_sheet", False)))
            self.template_path_var.set(self._to_text(values.get("template_path", "")))
            self.consent_template_path_var.set(self._to_text(values.get("consent_template_path", "")))
            self.texts_dir_var.set(self._to_text(values.get("texts_dir", "")))
            self.default_save_dir_var.set(self._to_text(values.get("default_save_dir", "")))
            self.conclusion_dragdrop_enabled_var.set(self._to_bool(values.get("conclusion_dragdrop_enabled", True)))
            hotkeys_map = normalize_hotkeys_map(values.get("hotkeys_map", {}))
            for action in HOTKEY_ACTIONS:
                var = self._hotkey_vars.get(action)
                if var is None:
                    continue
                var.set(format_hotkey_for_ui(hotkeys_map.get(action, "")))
            self._operation_table_sources = self._normalize_operation_source_slots(
                values.get("operation_table_sources", [])
            )
            payload = operation_table_sources_to_payload(
                self._collapse_operation_source_slots(self._operation_table_sources),
                self._to_text(values.get("operation_default_table_source_id", "")),
            )
            self._operation_default_table_source_id = self._to_text(
                payload.get("operation_default_table_source_id", "")
            )
            self._sync_operation_source_slots_to_vars()
        finally:
            self._trace_lock = False
        self._update_sheet_summary()
        self._validate_all()
        self._update_dirty_state()

    def _collect_values(self) -> Dict[str, object]:
        self._sync_operation_source_slots_from_vars()
        operation_payload = operation_table_sources_to_payload(
            self._collapse_operation_source_slots(getattr(self, "_operation_table_sources", [])),
            self._to_text(getattr(self, "_operation_default_table_source_id", "")),
        )
        return {
            "excel_path": self._to_text(self.excel_path_var.get()),
            "sheet_name": self._to_text(self.sheet_name_var.get()),
            "use_active_sheet": bool(self.use_active_sheet_var.get()),
            "template_path": self._to_text(self.template_path_var.get()),
            "consent_template_path": self._to_text(self.consent_template_path_var.get()),
            "texts_dir": self._to_text(self.texts_dir_var.get()),
            "default_save_dir": self._to_text(self.default_save_dir_var.get()),
            "conclusion_dragdrop_enabled": bool(self.conclusion_dragdrop_enabled_var.get()),
            "hotkeys_map": normalize_hotkeys_map(
                {action: self._to_text(var.get()) for action, var in self._hotkey_vars.items()}
            ),
            "operation_table_sources": operation_payload["operation_table_sources"],
            "operation_default_table_source_id": operation_payload["operation_default_table_source_id"],
        }

    def _is_dirty(self) -> bool:
        return self._collect_values() != self._initial_values

    def _update_dirty_state(self) -> None:
        self._dirty_var.set("Есть несохраненные изменения" if self._is_dirty() else "Все изменения сохранены")

    def _apply(self) -> bool:
        values = self._collect_values()
        if callable(self._on_apply):
            try:
                self._on_apply(values)
            except Exception as e:
                messagebox.showerror("Настройки", f"Не удалось применить настройки:\n{e}", parent=self)
                return False
        self._initial_values = dict(values)
        self._update_dirty_state()
        self._validate_all()
        return True

    def _sync_from_host(self) -> None:
        if not callable(self._get_values):
            return
        try:
            values = self._normalize_values(self._get_values())
        except Exception:
            return
        self._set_values(values)
        self._initial_values = dict(self._collect_values())
        self._update_dirty_state()

    def _update_sheet_summary(self) -> None:
        sheet_name = self._to_text(self.sheet_name_var.get())
        use_active = bool(self.use_active_sheet_var.get())
        if use_active:
            mode = "Используется активный лист Excel"
        elif sheet_name:
            mode = f"Лист по имени: {sheet_name}"
        else:
            mode = "Лист не выбран"
        self._sheet_summary_var.set(mode)

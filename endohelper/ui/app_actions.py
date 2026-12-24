import logging
import os
import tempfile
from dataclasses import dataclass
from typing import Optional, Tuple
from tkinter import filedialog

from endohelper.features import is_enabled
from endohelper.core.services.operation_table_sources_service import (
    MAX_OPERATION_TABLE_SOURCES,
    normalize_operation_table_sources,
)
from endohelper.ui.app_actions_background import AppActionsBackgroundMixin
from endohelper.ui.app_actions_generation import AppActionsGenerationMixin
from endohelper.ui.app_actions_lookup import AppActionsLookupMixin
from endohelper.core.services.document_service import (
    fill_template_document,
    preview_template_document,
    print_template_with_dialog,
)
from endohelper.core.services.generation_service import (
    build_generation_request,
    build_prepare_generation_log_lines,
    build_replacements_applied_log_lines,
    lookup_study_row,
    parse_batch_study_numbers,
    resolve_generation_output_dir,
    resolve_save_dialog_initial_dir,
    prepare_generation,
    validate_generation_inputs,
)


@dataclass
class PreparedPayload:
    fields: dict
    default_filename: str


class AppActionsMixin(AppActionsLookupMixin, AppActionsBackgroundMixin, AppActionsGenerationMixin):
    _study_lookup_delay_ms = 220
    _logger = logging.getLogger(__name__)

    def _legacy_table_context(self) -> dict:
        normalize = getattr(self, "_normalize", None)
        excel_path = str(getattr(self, "excel_path_var").get() or "").strip() if hasattr(self, "excel_path_var") else ""
        if callable(normalize):
            try:
                excel_path = normalize(excel_path)
            except Exception:
                pass
        return {
            "source_id": "legacy",
            "source_title": "Current table",
            "excel_path": excel_path,
            "sheet_name": str(getattr(self, "sheet_name_var").get() or "").strip() if hasattr(self, "sheet_name_var") else "",
            "use_active_sheet": bool(getattr(self, "use_active_sheet_var").get()) if hasattr(self, "use_active_sheet_var") else False,
            "column_mapping": dict(getattr(self, "column_mapping", {}) or {}),
            "column_start_cells": dict(getattr(self, "column_start_cells", {}) or {}),
        }

    def _resolve_study_table_context(self) -> dict:
        if not self._is_operation_mode():
            return self._legacy_table_context()

        base = self.get_selected_operation_base()
        binding = base.get("table_source_id") if isinstance(base, dict) else getattr(base, "table_source_id", "")
        selected_id = str(binding or "").strip()
        sources, default_id = normalize_operation_table_sources({
            "operation_table_sources": getattr(self, "operation_table_sources", []),
            "operation_default_table_source_id": getattr(self, "operation_default_table_source_id", ""),
        })
        if not sources and not selected_id:
            raise ValueError("Укажите таблицу для операции в настройках.")

        # Явная привязка не допускает подмены журнала даже при совпадении номера исследования.
        requested = (selected_id or default_id).casefold()
        source = next((item for item in sources if item.id.casefold() == requested), None)
        if source is None or not source.excel_path:
            title = source.title if source else selected_id
            for index in range(1, MAX_OPERATION_TABLE_SOURCES + 1):
                if requested == f"source_{index}":
                    title = f"Файл {index}"
                    break
            raise ValueError(
                f"Источник таблицы не найден. Для этой базы нужен «{title}». "
                "Проверьте таблицы в настройках и источник в редакторе баз операций."
            )
        return {
            "source_id": source.id,
            "source_title": source.title,
            "excel_path": self._normalize(source.excel_path),
            "sheet_name": source.sheet_name,
            "use_active_sheet": source.use_active_sheet,
            "column_mapping": source.column_mapping,
            "column_start_cells": source.column_start_cells,
        }

    def _format_saved_file_log(self, path: str) -> str:
        # Build log-friendly "file (folder)" string.
        try:
            if hasattr(self, "shorten_fio_in_log_var") and self.shorten_fio_in_log_var.get():
                from endohelper.ui.app_utils import display_name_with_folder

                return display_name_with_folder(path, True)
        except Exception:
            pass
        folder = os.path.dirname(path)
        base = os.path.basename(path)
        return f"{base} ({folder})" if folder else base

    def open_protocol_editor(self):
        # Open txt/json protocol editor window.
        if not is_enabled("protocol_editor"):
            self.log_err("Редактор протоколов отключён feature-флагом.")
            return
        try:
            from endohelper.ui.protocol_editor import ProtocolEditorWindow
        except Exception as e:
            self.log_err(f"Не удалось импортировать редактор протоколов: {e}")
            return

        texts_dir = (self.texts_dir_var.get() or "").strip()
        if not texts_dir:
            self.log_err("Не выбрана папка txt протокола.")
            return

        try:
            def _on_editor_saved():
                if getattr(self, "_compact", None):
                    self.load_text_variants_preserving_texts()
                else:
                    self.load_text_variants()
                refresh_operation_bases = getattr(self, "refresh_operation_bases", None)
                if callable(refresh_operation_bases):
                    try:
                        refresh_operation_bases()
                    except Exception:
                        pass

            ProtocolEditorWindow(
                self,
                texts_dir=texts_dir,
                on_saved=_on_editor_saved,
                log=self,
                hotkeys_map=getattr(self, "hotkeys_map", {}),
            )
            self.log_info("Открыт редактор протоколов.")
        except Exception as e:
            self.log_err(f"Не удалось открыть редактор протоколов: {e}")

from __future__ import annotations

import importlib
import os
import sys
from typing import Callable, Dict, List, Optional, Tuple


def _generation_service_module():
    module_name = "endohelper.core.services.generation_service"
    module = sys.modules.get(module_name)
    if module is None:
        module = importlib.import_module(module_name)
    return module


def resolve_save_dialog_initial_dir(
    preferred_dir: str,
    fallback_dir: str,
    is_dir: Callable[[str], bool],
) -> str:
    preferred = (preferred_dir or "").strip()
    if preferred and is_dir(preferred):
        return preferred
    return fallback_dir


def resolve_generation_output_dir(
    for_preview: bool,
    preferred_dir: str,
    temp_dir: str,
    fallback_dir: str,
    is_dir: Callable[[str], bool],
) -> str:
    if for_preview:
        return temp_dir
    return resolve_save_dialog_initial_dir(preferred_dir, fallback_dir, is_dir)


def build_generation_request(
    excel_path: str,
    template_path: str,
    study_no: str,
    output_dir: str,
    ignore_empty: bool,
    replacements=None,
    protocol_texts: Optional[Dict[str, str]] = None,
    sheet_name: Optional[str] = None,
    use_active_sheet: bool = False,
    column_map: Optional[Dict[str, str]] = None,
    column_cells: Optional[Dict[str, str]] = None,
):
    mod = _generation_service_module()
    return mod.GenerationRequest(
        excel_path=excel_path,
        template_path=template_path,
        study_no=study_no,
        output_dir=output_dir,
        ignore_empty=bool(ignore_empty),
        replacements=replacements,
        protocol_texts=protocol_texts if isinstance(protocol_texts, dict) else {},
        sheet_name=(sheet_name or "").strip() or None,
        use_active_sheet=bool(use_active_sheet),
        column_map=column_map if isinstance(column_map, dict) else None,
        column_cells=column_cells if isinstance(column_cells, dict) else None,
    )


def build_prepare_generation_log_lines(
    excel_path: str,
    template_path: str,
    study_no: str,
    sheet_name: Optional[str],
    use_active_sheet: bool,
) -> List[str]:
    lines = [
        f"Таблица: {excel_path}",
        f"Шаблон: {template_path}",
    ]
    if (sheet_name or "").strip():
        lines.append(
            f"Лист: {(sheet_name or '').strip()} | активный: {'да' if bool(use_active_sheet) else 'нет'}"
        )
    return lines


def build_replacements_applied_log_lines(fields: Dict[str, str]) -> List[str]:
    data = fields if isinstance(fields, dict) else {}
    return [
        f"Врач (после замен): {data.get('DoctorName', '')}",
        f"М/с (после замен): {data.get('NurseName', '')}",
        f"Аппарат (после замен): {data.get('DeviceNum', '')}",
    ]


def validate_generation_inputs(excel_path: str, template_path: str, study_no: str) -> None:
    mod = _generation_service_module()
    if not excel_path:
        raise mod.ValidationError("Не выбран Excel/ODS файл.")
    if not os.path.exists(excel_path):
        raise FileNotFoundError(f"Таблица не найдена: {excel_path}")

    if not template_path:
        raise mod.ValidationError("Не выбран шаблон протокола.")
    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Шаблон не найден: {template_path}")

    if not study_no:
        raise mod.ValidationError("Не указан № исследования.")


def _extract_prepare_result(raw_result) -> Tuple[Optional[Dict[str, str]], str]:
    fields = None
    suggested_output_path = ""

    if isinstance(raw_result, (tuple, list)):
        if len(raw_result) >= 1 and isinstance(raw_result[0], dict):
            fields = raw_result[0]
        if len(raw_result) >= 2 and isinstance(raw_result[1], str):
            suggested_output_path = raw_result[1]
    elif isinstance(raw_result, dict):
        fields = raw_result

    return fields, suggested_output_path


def _build_default_filename(
    fields: Dict[str, str],
    template_path: str,
    study_no: str,
    suggested_output_path: str,
) -> str:
    mod = _generation_service_module()
    if suggested_output_path:
        return os.path.basename(suggested_output_path)

    fio = (fields.get("PatientName") or fields.get("ФИО") or "").strip()
    number = (fields.get("ProtocolNum") or fields.get("№") or study_no or "").strip()
    if fio and number:
        base = f"{fio} №{number}"
    elif fio:
        base = fio
    else:
        base = f"Протокол №{study_no}"

    ext = os.path.splitext(template_path)[1].lower()
    if not ext or ext == ".doc" or not mod.is_supported_template_extension(ext):
        ext = ".docx"
    return f"{base}{ext}"


def prepare_generation(request):
    mod = _generation_service_module()
    validate_generation_inputs(request.excel_path, request.template_path, request.study_no)

    raw_result = mod.prepare_word_fields(
        excel_path=request.excel_path,
        template_path=request.template_path,
        study_no=request.study_no,
        output_dir=request.output_dir,
        ignore_empty=request.ignore_empty,
        replacements=request.replacements,
        protocol_texts=request.protocol_texts,
        sheet_name=request.sheet_name or None,
        use_active_sheet=request.use_active_sheet,
        column_map=request.column_map,
        column_cells=request.column_cells,
    )

    fields, suggested_output_path = _extract_prepare_result(raw_result)
    if not isinstance(fields, dict) or not fields:
        raise mod.ValidationError("Подготовка полей вернула пустой результат.")

    default_filename = _build_default_filename(
        fields=fields,
        template_path=request.template_path,
        study_no=request.study_no,
        suggested_output_path=suggested_output_path,
    )
    return mod.GenerationResult(
        fields=fields,
        suggested_output_path=suggested_output_path,
        default_filename=default_filename,
    )

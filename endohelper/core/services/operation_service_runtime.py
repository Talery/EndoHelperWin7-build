from __future__ import annotations

import datetime as dt
import os
from typing import Any, Dict, Iterable, Mapping

from endohelper.config.atomic_io import atomic_write_json
from endohelper.engines.registry import is_supported_template_extension
from endohelper.core.services.operation_service import (
    BASES_FILE_NAME,
    OperationBase,
    OperationBasesPayload,
    TIME_HHMM_RE,
)


def _clean_text(value: Any) -> str:
    return str(value or "").strip()


def _normalize_base(raw: Mapping[str, Any], index: int) -> OperationBase:
    title = _clean_text(raw.get("title"))
    table_source_id = _clean_text(raw.get("table_source_id"))
    service_code = _clean_text(raw.get("service_code"))
    operation_name = _clean_text(raw.get("operation_name"))
    main_disease = _clean_text(raw.get("main_disease"))
    operation_description = _clean_text(raw.get("operation_description"))
    operation_course = _clean_text(raw.get("operation_course"))
    medical_devices = _clean_text(raw.get("medical_devices"))

    if not title:
        title = operation_name or f"База {index + 1}"

    return OperationBase(
        title=title,
        table_source_id=table_source_id,
        service_code=service_code,
        operation_name=operation_name,
        main_disease=main_disease,
        operation_description=operation_description,
        operation_course=operation_course,
        medical_devices=medical_devices,
    )


def normalize_operation_bases_payload(payload: Any) -> OperationBasesPayload:
    if isinstance(payload, OperationBasesPayload):
        raw_default = _clean_text(payload.default_base)
        raw_items = list(payload.items or [])
        items = []
        used_titles = set()
        for index, item in enumerate(raw_items):
            if isinstance(item, OperationBase):
                normalized = OperationBase(
                    title=_clean_text(item.title) or f"База {index + 1}",
                    table_source_id=_clean_text(getattr(item, "table_source_id", "")),
                    service_code=_clean_text(item.service_code),
                    operation_name=_clean_text(item.operation_name),
                    main_disease=_clean_text(item.main_disease),
                    operation_description=_clean_text(item.operation_description),
                    operation_course=_clean_text(getattr(item, "operation_course", "")),
                    medical_devices=_clean_text(item.medical_devices),
                )
            elif isinstance(item, Mapping):
                normalized = _normalize_base(item, index=index)
            else:
                continue
            key = normalized.title.casefold()
            if key in used_titles:
                continue
            used_titles.add(key)
            items.append(normalized)

        if raw_default and raw_default.casefold() not in used_titles:
            raw_default = ""
        if not raw_default and items:
            raw_default = items[0].title
        return OperationBasesPayload(default_base=raw_default, items=items)

    raw = payload if isinstance(payload, Mapping) else {}
    raw_items = raw.get("items")
    if not isinstance(raw_items, Iterable) or isinstance(raw_items, (str, bytes, Mapping)):
        raw_items = []

    items = []
    used_titles = set()
    for index, item in enumerate(raw_items):
        if not isinstance(item, Mapping):
            continue
        normalized = _normalize_base(item, index=index)
        key = normalized.title.casefold()
        if key in used_titles:
            continue
        used_titles.add(key)
        items.append(normalized)

    default_base = _clean_text(raw.get("default_base"))
    if default_base and default_base.casefold() not in used_titles:
        default_base = ""
    if not default_base and items:
        default_base = items[0].title

    return OperationBasesPayload(default_base=default_base, items=items)


def load_operation_bases(path: str) -> OperationBasesPayload:
    target = str(path or "").strip()
    if not target or not os.path.exists(target):
        return OperationBasesPayload(default_base="", items=[])
    try:
        import json

        with open(target, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except Exception:
        return OperationBasesPayload(default_base="", items=[])
    return normalize_operation_bases_payload(raw)


def _payload_to_dict(payload: OperationBasesPayload) -> Dict[str, Any]:
    return {
        "default_base": payload.default_base,
        "items": [
            {
                "title": item.title,
                "table_source_id": item.table_source_id,
                "service_code": item.service_code,
                "operation_name": item.operation_name,
                "main_disease": item.main_disease,
                "operation_description": item.operation_description,
                "operation_course": item.operation_course,
                "medical_devices": item.medical_devices,
            }
            for item in (payload.items or [])
        ],
    }


def save_operation_bases(path: str, payload: Any) -> OperationBasesPayload:
    target = str(path or "").strip()
    if not target:
        raise ValueError(f"Не указан путь для сохранения {BASES_FILE_NAME}")
    normalized = normalize_operation_bases_payload(payload)
    parent = os.path.dirname(target)
    if parent:
        os.makedirs(parent, exist_ok=True)
    atomic_write_json(target, _payload_to_dict(normalized), ensure_ascii=False, indent=2)
    return normalized


def validate_time_hhmm(value: str) -> str:
    text = str(value or "").strip()
    match = TIME_HHMM_RE.match(text)
    if not match:
        raise ValueError("Неверный формат времени. Используйте HH:MM.")
    hour = int(match.group(1))
    minute = int(match.group(2))
    return f"{hour:02d}:{minute:02d}"


def _parse_date_dd_mm_yyyy(value: str) -> dt.date:
    raw = _clean_text(value).replace("\u00a0", " ")
    raw = raw.replace("г.", "").replace("г", "").strip()
    return dt.datetime.strptime(raw, "%d.%m.%Y").date()


def _format_date_with_suffix(value: str) -> str:
    text = _clean_text(value)
    if not text:
        return ""
    try:
        parsed = _parse_date_dd_mm_yyyy(text)
        return f"{parsed:%d.%m.%Y} г."
    except Exception:
        if text.endswith("г.") or text.endswith("г"):
            return text
        return f"{text} г."


def _format_date_time_ru(value: dt.datetime) -> str:
    return f"{value:%d.%m.%Y} г. {value:%H} час. {value:%M} мин."


def _format_duration_ru(delta: dt.timedelta) -> str:
    total_minutes = int(max(0, delta.total_seconds() // 60))
    hours = total_minutes // 60
    minutes = total_minutes % 60
    return f"{hours:02d} час. {minutes:02d} мин."


def _resolve_base(input_base: Any) -> OperationBase:
    if isinstance(input_base, OperationBase):
        return input_base
    if isinstance(input_base, Mapping):
        return _normalize_base(input_base, index=0)
    raise ValueError("Не выбрана база операции.")


def build_operation_fields(base_fields: Mapping[str, Any], operation_input: Mapping[str, Any]) -> Dict[str, str]:
    merged: Dict[str, str] = {
        str(k): "" if v is None else str(v)
        for k, v in (dict(base_fields or {})).items()
    }
    raw_input = dict(operation_input or {})

    operation_protocol_no = _clean_text(raw_input.get("operation_protocol_no"))
    if not operation_protocol_no:
        raise ValueError("Укажите № протокола операции.")

    anesthesiologist = _clean_text(raw_input.get("anesthesiologist"))
    assistant = _clean_text(raw_input.get("assistant"))

    start_hhmm = validate_time_hhmm(raw_input.get("start_time"))
    end_hhmm = validate_time_hhmm(raw_input.get("end_time"))

    date_raw = _clean_text(merged.get("Date"))
    if not date_raw:
        raise ValueError("Не заполнена дата исследования из таблицы.")
    try:
        base_date = _parse_date_dd_mm_yyyy(date_raw)
    except Exception:
        raise ValueError(f"Неверный формат даты в таблице: {date_raw}") from None

    base = _resolve_base(raw_input.get("base"))
    description_override = _clean_text(raw_input.get("operation_description"))
    course_override = _clean_text(raw_input.get("operation_course"))
    medical_devices_override = _clean_text(raw_input.get("operation_medical_devices"))

    start_hour, start_minute = [int(part) for part in start_hhmm.split(":")]
    end_hour, end_minute = [int(part) for part in end_hhmm.split(":")]
    start_dt = dt.datetime.combine(base_date, dt.time(hour=start_hour, minute=start_minute))
    end_dt = dt.datetime.combine(base_date, dt.time(hour=end_hour, minute=end_minute))
    if end_dt < start_dt:
        end_dt += dt.timedelta(days=1)
    duration = end_dt - start_dt
    if duration <= dt.timedelta(0):
        raise ValueError("Операция не может длиться 0 минут.")

    study_no = _clean_text(raw_input.get("study_no")) or _clean_text(merged.get("ProtocolNum"))

    merged["ProtocolNum"] = operation_protocol_no
    merged["OperationProtocolNum"] = operation_protocol_no
    merged["StudyNum"] = study_no
    merged["BirthDate"] = _format_date_with_suffix(merged.get("BirthDate", ""))
    merged["OperationStartDateTime"] = _format_date_time_ru(start_dt)
    merged["OperationEndDateTime"] = _format_date_time_ru(end_dt)
    merged["OperationDuration"] = _format_duration_ru(duration)
    merged["OperationCode"] = base.service_code
    merged["OperationName"] = base.operation_name
    merged["OperationMainDisease"] = base.main_disease
    merged["OperationDescription"] = description_override or base.operation_description
    merged["OperationCourse"] = course_override or base.operation_course
    merged["OperationMedicalDevices"] = medical_devices_override or base.medical_devices
    merged["AnesthesiologistName"] = anesthesiologist
    merged["AssistantName"] = assistant
    return merged


def resolve_operation_default_filename(patient_name: str, operation_protocol_no: str, template_ext: str) -> str:
    fio = _clean_text(patient_name) or "Протокол"
    number = _clean_text(operation_protocol_no) or "new"
    ext = _clean_text(template_ext).lower()
    if ext and not ext.startswith("."):
        ext = f".{ext}"
    if not ext or ext == ".doc" or not is_supported_template_extension(ext):
        ext = ".docx"
    return f"{fio} №{number}{ext}"

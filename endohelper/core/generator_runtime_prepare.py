from __future__ import annotations

import os
from typing import Dict, Optional

from endohelper.core.models import StudyRow
from endohelper.engines.registry import get_sheet_engine, is_supported_template_extension
from endohelper.utils import make_output_filename


def output_ext_from_template(template_path: str) -> str:
    ext = os.path.splitext(template_path)[1].lower()
    if is_supported_template_extension(ext) and ext != ".doc":
        return ext
    return ".docx"


def choose_sheet_engine(path: str):
    return get_sheet_engine(path)


def build_word_fields(study: StudyRow, protocol_texts: Optional[Dict[str, str]]) -> Dict[str, str]:
    protocol_texts = protocol_texts or {}
    fields = {
        "PatientName": study.fio,
        "BirthDate": study.birth,
        "PatientAddress": study.address,
        "Address": study.address,
        "Department": study.dept,
        "ProtocolNum": study.no,
        "DeviceNum": study.device,
        "DoctorName": study.doctor,
        "NurseName": study.nurse,
        "Date": study.date,
        "EsophagusText": protocol_texts.get("EsophagusText", ""),
        "StomachText": protocol_texts.get("StomachText", ""),
        "DuodenumText": protocol_texts.get("DuodenumText", ""),
        "ConclusionText": protocol_texts.get("ConclusionText", ""),
    }
    for raw_key, raw_value in protocol_texts.items():
        key = str(raw_key or "").strip()
        if not key or key in fields:
            continue
        fields[key] = "" if raw_value is None else str(raw_value)
    return fields


def suggest_output_path(output_dir: str, template_path: str, fio: str, no: str) -> str:
    os.makedirs(output_dir, exist_ok=True)
    base_name = os.path.splitext(make_output_filename({"ФИО": fio, "№": no}))[0]
    out_ext = output_ext_from_template(template_path)
    return os.path.join(output_dir, f"{base_name}{out_ext}")


def validate_prepare_inputs(excel_path: str, template_path: str, study_no: str) -> None:
    if not excel_path:
        raise ValueError("Не выбрана таблица")
    if not os.path.exists(excel_path):
        raise FileNotFoundError(f"Таблица не найдена: {excel_path}")

    if not template_path:
        raise ValueError("Не выбран шаблон протокола")
    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Шаблон не найден: {template_path}")

    if not study_no:
        raise ValueError("Не указан № исследования")


def validate_lookup_inputs(excel_path: str, study_no: str) -> None:
    if not excel_path:
        raise ValueError("Не выбрана таблица")
    if not os.path.exists(excel_path):
        raise FileNotFoundError(f"Таблица не найдена: {excel_path}")
    if not study_no:
        raise ValueError("Не указан № исследования")

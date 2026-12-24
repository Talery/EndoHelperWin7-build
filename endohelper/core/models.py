from dataclasses import dataclass
from typing import Dict, Optional, Tuple

ReplacementsMap = Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]


@dataclass(frozen=True)
class StudyRow:
    date: str
    no: str
    device: str
    fio: str
    birth: str
    address: str
    dept: str
    doctor: str
    nurse: str


@dataclass(frozen=True)
class ColumnMap:
    date: str
    no: str
    device: str
    fio: str
    birth: str
    address: str
    dept: str
    doctor: str
    nurse: str


@dataclass(frozen=True)
class GenerationRequest:
    excel_path: str
    template_path: str
    study_no: str
    output_dir: str
    ignore_empty: bool
    replacements: Optional[ReplacementsMap] = None
    protocol_texts: Optional[Dict[str, str]] = None
    sheet_name: Optional[str] = None
    use_active_sheet: bool = False
    column_map: Optional[Dict[str, str]] = None
    column_cells: Optional[Dict[str, str]] = None


@dataclass(frozen=True)
class GenerationResult:
    fields: Dict[str, str]
    suggested_output_path: str
    default_filename: str


__all__ = [
    "ReplacementsMap",
    "StudyRow",
    "ColumnMap",
    "GenerationRequest",
    "GenerationResult",
]

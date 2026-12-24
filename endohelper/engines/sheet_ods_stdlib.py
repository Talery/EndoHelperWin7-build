from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, List, Optional, Tuple
from zipfile import BadZipFile, ZipFile
import xml.etree.ElementTree as ET


from endohelper.engines.sheet_base import missing_sheet


_CONTENT_XML = "content.xml"
_MAX_HEADER_COLUMNS = 2048

_NS_OFFICE = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
_NS_TABLE = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
_NS_TEXT = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"

_TAG_OFFICE_BODY = f"{{{_NS_OFFICE}}}body"
_TAG_OFFICE_SPREADSHEET = f"{{{_NS_OFFICE}}}spreadsheet"
_TAG_TABLE = f"{{{_NS_TABLE}}}table"
_TAG_TABLE_ROW = f"{{{_NS_TABLE}}}table-row"
_TAG_TABLE_CELL = f"{{{_NS_TABLE}}}table-cell"
_TAG_COVERED_TABLE_CELL = f"{{{_NS_TABLE}}}covered-table-cell"
_TAG_TEXT_P = f"{{{_NS_TEXT}}}p"

_ATTR_TABLE_NAME = f"{{{_NS_TABLE}}}name"
_ATTR_ROWS_REPEATED = f"{{{_NS_TABLE}}}number-rows-repeated"
_ATTR_COLS_REPEATED = f"{{{_NS_TABLE}}}number-columns-repeated"
_ATTR_VALUE_TYPE = f"{{{_NS_OFFICE}}}value-type"
_ATTR_VALUE = f"{{{_NS_OFFICE}}}value"
_ATTR_STRING_VALUE = f"{{{_NS_OFFICE}}}string-value"
_ATTR_DATE_VALUE = f"{{{_NS_OFFICE}}}date-value"
_ATTR_BOOLEAN_VALUE = f"{{{_NS_OFFICE}}}boolean-value"
_ATTR_TIME_VALUE = f"{{{_NS_OFFICE}}}time-value"


class _EzodfUnavailable(RuntimeError):
    """Raised when optional ezodf/lxml dependency is unavailable."""


@dataclass(frozen=True)
class _StdlibSheet:
    name: str
    element: ET.Element


@dataclass(frozen=True)
class _StdlibOdsDocument:
    sheets: Tuple[_StdlibSheet, ...]

    def pick_sheet(self, sheet_name: Optional[str]) -> _StdlibSheet:
        wanted = (sheet_name or "").strip()
        if wanted:
            for sheet in self.sheets:
                if sheet.name == wanted:
                    return sheet
            raise missing_sheet(wanted)
        return self.sheets[0]


def _safe_positive_int(raw: Optional[str], default: int = 1) -> int:
    try:
        val = int(str(raw).strip())
        return val if val > 0 else default
    except Exception:
        return default


def _strip_trailing_blanks(values: List[Any]) -> List[Any]:
    out = list(values)
    while out and out[-1] in (None, ""):
        out.pop()
    return out


def _cell_text(cell_el: ET.Element) -> str:
    paragraphs = ["".join(p.itertext()).strip() for p in cell_el.findall(f".//{_TAG_TEXT_P}")]
    paragraphs = [p for p in paragraphs if p]
    if paragraphs:
        return "\n".join(paragraphs)
    return "".join(cell_el.itertext()).strip()


def _normalize_numeric_text(raw: Optional[str]) -> Any:
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    try:
        num = float(text)
        if num.is_integer():
            return int(num)
        return num
    except Exception:
        return text


def _cell_value(cell_el: ET.Element) -> Any:
    value_type = (cell_el.get(_ATTR_VALUE_TYPE) or "").strip().lower()
    if value_type in {"float", "percentage", "currency"}:
        return _normalize_numeric_text(cell_el.get(_ATTR_VALUE))
    if value_type == "boolean":
        raw = (cell_el.get(_ATTR_BOOLEAN_VALUE) or "").strip().lower()
        if raw in {"true", "false"}:
            return raw == "true"
        return _cell_text(cell_el)
    if value_type == "date":
        return (cell_el.get(_ATTR_DATE_VALUE) or "").strip() or _cell_text(cell_el)
    if value_type == "time":
        return (cell_el.get(_ATTR_TIME_VALUE) or "").strip() or _cell_text(cell_el)
    if value_type == "string":
        text = (cell_el.get(_ATTR_STRING_VALUE) or "").strip()
        return text if text else _cell_text(cell_el)
    return _cell_text(cell_el)


def _expand_row_values(row_el: ET.Element, max_columns: Optional[int]) -> List[Any]:
    values: List[Any] = []
    for cell_el in list(row_el):
        if cell_el.tag not in {_TAG_TABLE_CELL, _TAG_COVERED_TABLE_CELL}:
            continue
        repeat = _safe_positive_int(cell_el.get(_ATTR_COLS_REPEATED), default=1)
        if max_columns is not None:
            remaining = max_columns - len(values)
            if remaining <= 0:
                break
            repeat = min(repeat, remaining)
        value = None if cell_el.tag == _TAG_COVERED_TABLE_CELL else _cell_value(cell_el)
        if repeat == 1:
            values.append(value)
        elif repeat > 1:
            values.extend([value] * repeat)
    return values


def _iter_rows_with_repeat(table_el: ET.Element, max_columns: Optional[int]) -> Iterable[Tuple[List[Any], int]]:
    for row_el in list(table_el):
        if row_el.tag != _TAG_TABLE_ROW:
            continue
        repeat = _safe_positive_int(row_el.get(_ATTR_ROWS_REPEATED), default=1)
        yield _expand_row_values(row_el, max_columns=max_columns), repeat


def _coerce_header_row(values: List[Any]) -> List[str]:
    return [str(v).strip() if v not in (None, "") else "" for v in _strip_trailing_blanks(values)]


def _cell_to_match_text(value: Any) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _open_stdlib_ods(path: str) -> _StdlibOdsDocument:
    try:
        with ZipFile(path, "r") as zf:
            try:
                content = zf.read(_CONTENT_XML)
            except KeyError as exc:
                raise ValueError("В ODS отсутствует content.xml") from exc
    except BadZipFile as exc:
        raise ValueError("Файл ODS поврежден или не является zip-архивом") from exc

    try:
        root = ET.fromstring(content)
    except ET.ParseError as exc:
        raise ValueError("Не удалось разобрать content.xml в ODS") from exc

    body = root.find(_TAG_OFFICE_BODY)
    if body is None:
        raise ValueError("Некорректная структура ODS: отсутствует office:body")
    spreadsheet = body.find(_TAG_OFFICE_SPREADSHEET)
    if spreadsheet is None:
        raise ValueError("Некорректная структура ODS: отсутствует office:spreadsheet")

    sheet_elements = [el for el in list(spreadsheet) if el.tag == _TAG_TABLE]
    sheets: List[_StdlibSheet] = []
    for idx, table_el in enumerate(sheet_elements, start=1):
        name = (table_el.get(_ATTR_TABLE_NAME) or "").strip() or f"Sheet{idx}"
        sheets.append(_StdlibSheet(name=name, element=table_el))
    return _StdlibOdsDocument(sheets=tuple(sheets))

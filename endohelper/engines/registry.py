from __future__ import annotations

import os
from typing import Callable, Dict, Tuple

from endohelper.engines.sheet_base import SheetEngine
from endohelper.engines.template_base import TemplateEngine
from endohelper.features import is_enabled

SheetFactory = Callable[[], SheetEngine]
TemplateFactory = Callable[[], TemplateEngine]

_SHEET_REGISTRY: Dict[str, Tuple[SheetFactory, bool]] = {}
_TEMPLATE_REGISTRY: Dict[str, TemplateFactory] = {}
_REGISTRIES_READY = False


def _resolve_ext(path_or_ext: str) -> str:
    raw = (path_or_ext or "").strip().lower()
    if not raw:
        return ""
    if raw.startswith(".") and "/" not in raw and "\\" not in raw:
        return raw
    return os.path.splitext(raw)[1].lower()


def _build_sheet_registry() -> Dict[str, Tuple[SheetFactory, bool]]:
    def _xlsx_factory() -> SheetEngine:
        from endohelper.engines.sheet_xlsx_openpyxl import XlsxSheetEngine

        return XlsxSheetEngine()

    def _ods_factory() -> SheetEngine:
        from endohelper.engines.sheet_ods import OdsSheetEngine

        return OdsSheetEngine()

    registry: Dict[str, Tuple[SheetFactory, bool]] = {
        ".xlsx": (_xlsx_factory, True),
        ".xlsm": (_xlsx_factory, True),
    }
    if is_enabled("engine_ods"):
        registry[".ods"] = (_ods_factory, False)
    return registry


def _build_template_registry() -> Dict[str, TemplateFactory]:
    def _word_factory() -> TemplateEngine:
        from endohelper.engines.template_word_com_placeholders import WordComPlaceholderEngine

        return WordComPlaceholderEngine()

    def _odt_factory() -> TemplateEngine:
        from endohelper.engines.template_odt_placeholders import OdtPlaceholderEngine

        return OdtPlaceholderEngine()

    registry: Dict[str, TemplateFactory] = {}
    if is_enabled("engine_word_com"):
        for ext in (".doc", ".docx", ".docm", ".dotx", ".dotm"):
            registry[ext] = _word_factory
    if is_enabled("engine_odt"):
        registry[".odt"] = _odt_factory
    return registry


def _ensure_registries() -> None:
    global _REGISTRIES_READY, _SHEET_REGISTRY, _TEMPLATE_REGISTRY
    if _REGISTRIES_READY:
        return
    _SHEET_REGISTRY = _build_sheet_registry()
    _TEMPLATE_REGISTRY = _build_template_registry()
    _REGISTRIES_READY = True


def reset_registries() -> None:
    global _REGISTRIES_READY, _SHEET_REGISTRY, _TEMPLATE_REGISTRY
    _SHEET_REGISTRY = {}
    _TEMPLATE_REGISTRY = {}
    _REGISTRIES_READY = False


def list_supported_sheet_extensions() -> Tuple[str, ...]:
    _ensure_registries()
    return tuple(sorted(_SHEET_REGISTRY.keys()))


def list_supported_template_extensions() -> Tuple[str, ...]:
    _ensure_registries()
    return tuple(sorted(_TEMPLATE_REGISTRY.keys()))


def is_supported_sheet_extension(path_or_ext: str) -> bool:
    _ensure_registries()
    ext = _resolve_ext(path_or_ext)
    return ext in _SHEET_REGISTRY


def is_supported_template_extension(path_or_ext: str) -> bool:
    _ensure_registries()
    ext = _resolve_ext(path_or_ext)
    return ext in _TEMPLATE_REGISTRY


def pick_sheet_engine(path_or_ext: str) -> Tuple[SheetEngine, bool]:
    _ensure_registries()
    ext = _resolve_ext(path_or_ext)
    picked = _SHEET_REGISTRY.get(ext)
    if picked is None:
        raise ValueError(f"Неподдерживаемый формат таблицы: {ext} (нужно .xlsx/.xlsm/.ods)")
    factory, is_excel = picked
    return factory(), is_excel


def get_sheet_engine(path_or_ext: str) -> SheetEngine:
    engine, _ = pick_sheet_engine(path_or_ext)
    return engine


def get_template_engine(path_or_ext: str) -> TemplateEngine:
    _ensure_registries()
    ext = _resolve_ext(path_or_ext)
    factory = _TEMPLATE_REGISTRY.get(ext)
    if factory is None:
        raise ValueError(f"Неподдерживаемый формат шаблона/файла: {ext}")
    return factory()

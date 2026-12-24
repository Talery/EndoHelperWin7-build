"""Package-first namespace for engine adapters and registries."""

from endohelper.engines.placeholders import (
    apply_placeholders,
    extract_placeholder_keys,
    normalize_fields,
)
from endohelper.engines.registry import (
    get_sheet_engine,
    get_template_engine,
    is_supported_sheet_extension,
    is_supported_template_extension,
    pick_sheet_engine,
)
from endohelper.engines.sheet_base import SheetEngine
from endohelper.engines.template_base import TemplateEngine

__all__ = [
    "SheetEngine",
    "TemplateEngine",
    "apply_placeholders",
    "extract_placeholder_keys",
    "normalize_fields",
    "get_sheet_engine",
    "get_template_engine",
    "pick_sheet_engine",
    "is_supported_sheet_extension",
    "is_supported_template_extension",
]

from typing import Any

from endohelper.utils import is_blank as _is_blank


def is_blank(value: Any) -> bool:
    # Совместимость: обёртка над utils.is_blank.
    return _is_blank(value)

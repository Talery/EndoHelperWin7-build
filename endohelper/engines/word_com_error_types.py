from __future__ import annotations

from typing import Tuple, Type


def _collect_word_com_operation_errors() -> Tuple[Type[BaseException], ...]:
    base_types = [AttributeError, OSError, RuntimeError, TypeError, ValueError]
    try:
        import pywintypes  # type: ignore[import-not-found]
    except (ImportError, OSError):
        return tuple(base_types)
    com_error = getattr(pywintypes, "com_error", None)
    if isinstance(com_error, type) and issubclass(com_error, BaseException):
        base_types.append(com_error)
    return tuple(base_types)


WORD_COM_OPERATION_ERRORS: Tuple[Type[BaseException], ...] = _collect_word_com_operation_errors()
WORD_COM_IMPORT_ERRORS: Tuple[Type[BaseException], ...] = (ImportError, OSError)


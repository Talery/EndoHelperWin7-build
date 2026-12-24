import os
from typing import Callable, List, Optional


def table_headers_engine_for_ext(ext: str):
    # Pick headers engine by file extension.
    try:
        from endohelper.engines.registry import pick_sheet_engine

        engine, _ = pick_sheet_engine(ext)
        return engine
    except Exception:
        return None


def get_table_headers(
    path: str,
    sheet_name: Optional[str],
    use_active_sheet: bool,
    engine_resolver: Optional[Callable[[str], object]] = None,
) -> List[str]:
    if not path or not os.path.exists(path):
        return []
    ext = os.path.splitext(path)[1].lower()
    try:
        resolver = engine_resolver or table_headers_engine_for_ext
        engine = resolver(ext)
        if engine is not None:
            return engine.list_headers(path, sheet_name, use_active_sheet)
    except Exception:
        return []
    return []

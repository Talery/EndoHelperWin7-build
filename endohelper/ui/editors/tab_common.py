from __future__ import annotations

import os
from typing import Callable, List, Optional, Sequence, Tuple


def resolve_file_options(raw_options, fallback_files: Sequence[str]) -> List[Tuple[str, str]]:
    options: List[Tuple[str, str]] = []
    for item in raw_options or []:
        if not isinstance(item, (tuple, list)) or len(item) < 2:
            continue
        label = str(item[0] or "").strip()
        filename = str(item[1] or "").strip()
        if label and filename:
            options.append((label, filename))
    if options:
        return options
    return [(str(filename), str(filename)) for filename in fallback_files]


def selected_option_filename(selected_value: str, options: Sequence[Tuple[str, str]], default_filename: str) -> str:
    selected = str(selected_value or "").strip()
    for label, filename in options:
        if selected == label or selected == filename:
            return filename
    return selected or str(default_filename or "").strip()


def selected_option_label(selected_value: str, options: Sequence[Tuple[str, str]]) -> str:
    selected = str(selected_value or "").strip()
    for label, filename in options:
        if selected == label or selected == filename:
            return label
    return selected


def resolve_existing_path(
    filename: str,
    *,
    path_resolver: Callable[[str], str],
    resolve_section: Callable[[str], str],
    legacy_name_for_section: Callable[[str], str],
    path_exists: Callable[[str], bool] = os.path.exists,
) -> Tuple[str, str]:
    requested = str(filename or "").strip()
    direct_path = path_resolver(requested)
    if path_exists(direct_path):
        return direct_path, requested

    section = str(resolve_section(requested) or "").strip()
    if not section:
        return direct_path, requested

    legacy_name = str(legacy_name_for_section(section) or "").strip()
    if not legacy_name or legacy_name == requested:
        return direct_path, requested

    legacy_path = path_resolver(legacy_name)
    if path_exists(legacy_path):
        return legacy_path, legacy_name
    return direct_path, requested


def selected_list_key(lst, items_order: Sequence[str], current_key: Optional[str]) -> Optional[str]:
    selected = lst.curselection()
    if not selected:
        if current_key in items_order:
            return current_key
        return None
    idx = int(selected[0])
    if idx < 0 or idx >= len(items_order):
        return None
    return str(items_order[idx] or "")


def index_for_key(items_order: Sequence[str], key: Optional[str]) -> int:
    target = str(key or "").strip()
    if not target:
        return -1
    try:
        return list(items_order).index(target)
    except ValueError:
        return -1


def select_list_index(lst, items_order: Sequence[str], idx: int) -> None:
    if idx < 0 or idx >= len(items_order):
        return
    lst.selection_clear(0, "end")
    lst.selection_set(idx)
    lst.activate(idx)
    try:
        lst.see(idx)
    except Exception:
        pass


def sync_listbox(lst, items_order: Sequence[str]) -> None:
    lst.delete(0, "end")
    for key in items_order:
        lst.insert("end", key)

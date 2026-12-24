import logging
from typing import List, Optional, Tuple

import tkinter as tk

from endohelper.ui.app_utils_tooltip import ToolTip


DEFAULT_LOG_FILE = "endohelper.log"
DEFAULT_PROTOCOL_TEXTS_DIR = "protocol_texts_gastroscopy"
LEGACY_PROTOCOL_TEXTS_DIRS = ("protocol_texts",)


def normalize_path(path: str) -> str:
    from endohelper.ui.app_utils_paths import normalize_path as _normalize_path_impl

    return _normalize_path_impl(path)


def get_app_dir() -> str:
    from endohelper.ui.app_utils_paths import get_app_dir as _get_app_dir_impl

    return _get_app_dir_impl()


def open_path(path: str) -> None:
    from endohelper.ui.app_utils_paths import open_path as _open_path_impl

    _open_path_impl(path)


def open_folder(path: str) -> None:
    from endohelper.ui.app_utils_paths import open_folder as _open_folder_impl

    _open_folder_impl(path)


def _table_headers_engine_for_ext(ext: str):
    from endohelper.ui.app_utils_headers import (
        table_headers_engine_for_ext as _table_headers_engine_for_ext_impl,
    )

    return _table_headers_engine_for_ext_impl(ext)


def get_table_headers(path: str, sheet_name: Optional[str], use_active_sheet: bool) -> List[str]:
    from endohelper.ui.app_utils_headers import get_table_headers as _get_table_headers_impl

    return _get_table_headers_impl(
        path=path,
        sheet_name=sheet_name,
        use_active_sheet=use_active_sheet,
        engine_resolver=_table_headers_engine_for_ext,
    )


def setup_file_logger(name: str = "endohelper", log_file: str = DEFAULT_LOG_FILE) -> logging.Logger:
    from endohelper.ui.app_utils_logging import setup_file_logger as _setup_file_logger_impl

    return _setup_file_logger_impl(name=name, log_file=log_file)


def _bind_text_widget_shortcuts(widget: tk.Misc) -> None:
    from endohelper.ui.text_shortcuts import _bind_text_widget_shortcuts as _bind_impl

    _bind_impl(widget)


def install_text_shortcuts(root: tk.Misc) -> None:
    from endohelper.ui.text_shortcuts import install_text_shortcuts as _install_impl

    _install_impl(root)


def ensure_protocol_texts_near_exe(
    folder_name: str = DEFAULT_PROTOCOL_TEXTS_DIR,
    legacy_folder_names: Optional[Tuple[str, ...]] = None,
) -> str:
    from endohelper.ui.app_utils_protocol_texts import (
        ensure_protocol_texts_near_exe as _ensure_protocol_texts_near_exe_impl,
    )

    return _ensure_protocol_texts_near_exe_impl(folder_name, legacy_folder_names)


def _split_name_and_protocol_num(name_no_ext: str) -> Tuple[str, str]:
    from endohelper.ui.app_utils_display import split_name_and_protocol_num

    return split_name_and_protocol_num(name_no_ext)


def fio_to_initials(text: str) -> str:
    from endohelper.ui.app_utils_display import fio_to_initials as _fio_to_initials_impl

    return _fio_to_initials_impl(text)


def display_name_with_folder(save_path: str, shorten: bool) -> str:
    from endohelper.ui.app_utils_display import display_name_with_folder as _display_name_with_folder_impl

    return _display_name_with_folder_impl(save_path, shorten)


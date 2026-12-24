from __future__ import annotations

import logging
import os
import re
import tempfile
import threading
import time
from typing import Set

_LOGGER = logging.getLogger(__name__)
_CLEANUP_STATE_LOCK = threading.Lock()
_CLEANUP_STATE = {
    "running": False,
    "last_started": 0.0,
}


def _cleanup_preview_dir(path: str) -> None:
    if os.path.islink(path) or not re.fullmatch(r"endohelper_preview_(?:odt_)?[a-z0-9_]{8}", os.path.basename(path)):
        return
    try:
        if os.path.normcase(os.path.dirname(os.path.realpath(path))) != os.path.normcase(os.path.realpath(tempfile.gettempdir())):
            return
        names = os.listdir(path)
        # A document open in an editor may have a companion lock file.
        if any(name.startswith(("~$", ".~lock.")) for name in names):
            return
        for name in names:
            suffix = os.path.basename(path)[len("endohelper_preview_"):]
            if name in {
                "preview.doc", "preview.docx", "preview.docm", "preview.odt",
                os.path.basename(path) + ".odt",
                f"print.{suffix}.doc", f"print.{suffix}.docx", f"print.{suffix}.docm",
                f"print.{suffix}.dotx", f"print.{suffix}.dotm",
                f"preview.{suffix}.dotx", f"preview.{suffix}.dotm",
                f"preview.{suffix}.doc", f"preview.{suffix}.docx", f"preview.{suffix}.docm",
            }:
                os.remove(os.path.join(path, name))
        os.rmdir(path)
    except OSError:
        # Retry locked previews on a later launch. Preserve unrelated files.
        return


def _register_preview_dir(path: str, preview_dirs: Set[str]) -> None:
    preview_dirs.add(path)


def _cleanup_registered_preview_dirs(preview_dirs: Set[str]) -> None:
    for path in list(preview_dirs):
        _cleanup_preview_dir(path)
    preview_dirs.clear()


def _cleanup_stale_preview_dirs(
    preview_dir_prefix: str,
    preview_dirs: Set[str],
    max_age_seconds: int = 7 * 24 * 60 * 60,
) -> None:
    now = time.time()
    temp_root = tempfile.gettempdir()
    try:
        names = os.listdir(temp_root)
    except OSError:
        return
    for name in names:
        if re.fullmatch(r"endohelper_print_[a-z0-9_]{8}\.(?:docx?|docm|dotx|dotm|odt)", name):
            legacy = os.path.join(temp_root, name)
            try:
                if not os.path.islink(legacy) and now - os.path.getmtime(legacy) >= max_age_seconds:
                    os.remove(legacy)
            except OSError:
                pass
            continue
        if not name.startswith(preview_dir_prefix):
            continue
        full = os.path.join(temp_root, name)
        if full in preview_dirs:
            continue
        try:
            if not os.path.isdir(full):
                continue
            age = now - os.path.getmtime(full)
            if age < max_age_seconds:
                continue
        except OSError:
            continue
        _cleanup_preview_dir(full)


def _run_scheduled_cleanup(
    preview_dir_prefix: str,
    preview_dirs: Set[str],
    max_age_seconds: int,
    logger,
) -> None:
    try:
        logger.info("[FIX] preview_cleanup stage=start prefix=%s", preview_dir_prefix)
        _cleanup_stale_preview_dirs(
            preview_dir_prefix,
            preview_dirs,
            max_age_seconds=max_age_seconds,
        )
        logger.info("[FIX] preview_cleanup stage=done prefix=%s", preview_dir_prefix)
    except Exception:
        logger.exception("[FIX] preview_cleanup stage=error prefix=%s", preview_dir_prefix)
    finally:
        with _CLEANUP_STATE_LOCK:
            _CLEANUP_STATE["running"] = False


def _schedule_stale_preview_dirs_cleanup(
    preview_dir_prefix: str,
    preview_dirs: Set[str],
    *,
    max_age_seconds: int = 7 * 24 * 60 * 60,
    min_interval_seconds: float = 300.0,
    logger=None,
) -> bool:
    cleanup_logger = logger or _LOGGER
    now = time.monotonic()
    with _CLEANUP_STATE_LOCK:
        if bool(_CLEANUP_STATE.get("running")):
            cleanup_logger.debug("[FIX] preview_cleanup stage=skip reason=running prefix=%s", preview_dir_prefix)
            return False
        last_started = float(_CLEANUP_STATE.get("last_started", 0.0) or 0.0)
        if last_started and min_interval_seconds > 0 and (now - last_started) < min_interval_seconds:
            cleanup_logger.debug("[FIX] preview_cleanup stage=skip reason=throttled prefix=%s", preview_dir_prefix)
            return False
        _CLEANUP_STATE["running"] = True
        _CLEANUP_STATE["last_started"] = now

    thread = threading.Thread(
        target=_run_scheduled_cleanup,
        kwargs={
            "preview_dir_prefix": preview_dir_prefix,
            "preview_dirs": preview_dirs,
            "max_age_seconds": max_age_seconds,
            "logger": cleanup_logger,
        },
        name="EndoHelperPreviewCleanup",
        daemon=True,
    )
    thread.start()
    cleanup_logger.info("[FIX] preview_cleanup stage=scheduled prefix=%s", preview_dir_prefix)
    return True

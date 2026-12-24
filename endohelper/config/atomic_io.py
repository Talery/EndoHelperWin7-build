import json
import os
import tempfile
from typing import Any

_TMP_PREFIX = ".endohelper_tmp_"


def atomic_write_text(path: str, text: str, encoding: str = "utf-8") -> None:
    target = os.path.abspath(str(path or "").strip())
    if not target:
        raise ValueError("Target path is required")

    directory = os.path.dirname(target) or "."
    os.makedirs(directory, exist_ok=True)

    fd = None
    tmp_path = ""
    try:
        fd, tmp_path = tempfile.mkstemp(prefix=_TMP_PREFIX, suffix=".tmp", dir=directory, text=True)
        with os.fdopen(fd, "w", encoding=encoding, newline="\n") as f:
            fd = None
            f.write(str(text or ""))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, target)
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except Exception:
                pass
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass


def atomic_write_json(path: str, payload: Any, ensure_ascii: bool = False, indent: int = 2) -> None:
    text = json.dumps(payload, ensure_ascii=ensure_ascii, indent=indent)
    atomic_write_text(path, text, encoding="utf-8")


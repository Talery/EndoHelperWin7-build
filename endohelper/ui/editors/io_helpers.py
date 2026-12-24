import os
import json
from typing import Any


def ensure_dir_for(path: str) -> None:
    # Создать директорию для файла, если нужно.
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)


def backup_file(path: str) -> None:
    # Создать .bak копию файла.
    if not os.path.exists(path):
        return
    try:
        with open(path, "rb") as src, open(path + ".bak", "wb") as dst:
            dst.write(src.read())
    except Exception:
        pass


def read_text(path: str) -> str:
    # Прочитать текстовый файл безопасно.
    if not path or not os.path.exists(path):
        return ""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


def write_text(path: str, content: str) -> None:
    # Записать текст в файл с бэкапом.
    ensure_dir_for(path)
    backup_file(path)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def read_json(path: str) -> Any:
    # Прочитать JSON-файл безопасно.
    if not path or not os.path.exists(path):
        return None
    try:
        raw = read_text(path)
        if not raw.strip():
            return None
        return json.loads(raw)
    except Exception:
        return None


def write_json(path: str, data: Any) -> None:
    # Записать JSON в файл с бэкапом.
    ensure_dir_for(path)
    backup_file(path)
    pretty = json.dumps(data, ensure_ascii=False, indent=2)
    with open(path, "w", encoding="utf-8") as f:
        f.write(pretty + "\n")

import os
import subprocess
import sys


def normalize_path(path: str) -> str:
    path = (path or "").strip()
    return os.path.normpath(path) if path else ""


def get_app_dir() -> str:
    # Return application directory:
    # frozen build -> folder with executable, source run -> project root.
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.basename(base_dir).lower() == "endohelper":
        return os.path.dirname(base_dir)
    return base_dir


def open_path(path: str) -> None:
    if not path:
        return
    target = normalize_path(path)
    if not target:
        return
    try:
        if sys.platform.startswith("win"):
            os.startfile(target)  # type: ignore[attr-defined]
        elif sys.platform.startswith("darwin"):
            subprocess.Popen(["open", target])
        else:
            subprocess.Popen(["xdg-open", target])
    except Exception:
        pass


def open_folder(path: str) -> None:
    if not path:
        return
    path = normalize_path(path)
    os.makedirs(path, exist_ok=True)
    open_path(path)

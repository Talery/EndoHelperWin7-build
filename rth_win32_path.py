import os
import sys
import tempfile

# Ensure pywin32 directories are importable at runtime (win32api, win32com, etc.).
base = getattr(sys, "_MEIPASS", None)
if not base:
    base = os.path.dirname(sys.executable)

for rel in ("win32", "win32com", "win32comext", "pythonwin", os.path.join("win32", "lib")):
    p = os.path.join(base, rel)
    if os.path.isdir(p) and p not in sys.path:
        sys.path.insert(0, p)

# Ensure win32com gencache uses a writable folder (avoids gen_py errors).
gen_dir = os.environ.get("GENPY_DIR")
if not gen_dir:
    gen_dir = os.path.join(tempfile.gettempdir(), "pywin32_gen_py")
    os.environ["GENPY_DIR"] = gen_dir
try:
    os.makedirs(gen_dir, exist_ok=True)
except Exception:
    pass

try:
    import win32com.client.gencache as gencache  # type: ignore
    gencache.is_readonly = False
    gencache.GetGeneratePath()
except Exception:
    pass

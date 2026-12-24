import ast
import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
CORE_DIR = ROOT / "endohelper" / "core"
FORBIDDEN_ROOTS = {
    "tkinter",
    "Tkinter",
    "_tkinter",
    "win32com",
    "pythoncom",
    "pywintypes",
    "comtypes",
}


class TestCoreImports(unittest.TestCase):
    def test_ui_app_import_does_not_load_heavy_dependencies(self):
        code = (
            "import logging.handlers, sys\n"
            "logging.handlers.RotatingFileHandler = lambda *a, **k: logging.NullHandler()\n"
            "import endohelper.ui.app\n"
            "print(sorted(n for n in "
            "('openpyxl', 'ezodf', 'lxml', 'lxml.etree') if n in sys.modules))\n"
        )
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "[]")

    def test_core_has_no_direct_tkinter_ui_or_com_imports(self):
        violations = []
        for path in sorted(CORE_DIR.rglob("*.py")):
            package = ".".join(path.relative_to(ROOT).with_suffix("").parts[:-1])
            tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
            for node in ast.walk(tree):
                targets = []
                if isinstance(node, ast.Import):
                    targets = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    base = node.module or ""
                    if node.level:
                        base = importlib.util.resolve_name("." * node.level + base, package)
                    targets = [f"{base}.{alias.name}" if base else alias.name for alias in node.names]
                for target in targets:
                    if self._forbidden(target):
                        violations.append(
                            f"{path.relative_to(ROOT)}:{node.lineno}: {target}"
                        )
        self.assertEqual(violations, [], "\n".join(violations))

    @staticmethod
    def _forbidden(module: str) -> bool:
        root = module.split(".", 1)[0]
        return root in FORBIDDEN_ROOTS or module == "endohelper.ui" or module.startswith(
            "endohelper.ui."
        )


if __name__ == "__main__":
    unittest.main()

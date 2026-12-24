import unittest
from pathlib import Path


SUSPICIOUS_MOJIBAKE_CODEPOINTS = (
    0x0403,
    0x0409,
    0x040C,
    0x040E,
    0x040F,
    0x0452,
    0x0453,
    0x0454,
    0x0455,
    0x0457,
    0x0458,
    0x0459,
    0x045A,
    0x045B,
    0x045C,
    0x045F,
    0x045E,
)
SUSPICIOUS_MOJIBAKE_CHARS = {chr(cp) for cp in SUSPICIOUS_MOJIBAKE_CODEPOINTS}
TEXT_SUFFIXES = {".py", ".md", ".json", ".txt", ".bat", ".spec"}
SKIP_DIR_NAMES = {".git", "venv", "venv38", "dist", "build", "__pycache__"}
SKIP_FILE_NAMES = {"endohelper.log"}


class TestEncodingHygiene(unittest.TestCase):
    def test_no_mojibake_chars_in_text_sources(self):
        root = Path(__file__).resolve().parent.parent
        bad_entries = []

        for path in root.rglob("*"):
            if not path.is_file():
                continue
            if any(part in SKIP_DIR_NAMES for part in path.parts):
                continue
            if path.name in SKIP_FILE_NAMES:
                continue
            if path.suffix.lower() not in TEXT_SUFFIXES:
                continue

            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                bad_entries.append(f"{path.relative_to(root)}: not utf-8")
                continue

            for line_no, line in enumerate(text.splitlines(), start=1):
                if any(ch in line for ch in SUSPICIOUS_MOJIBAKE_CHARS):
                    bad_entries.append(f"{path.relative_to(root)}:{line_no}")
                    break

        self.assertEqual(
            bad_entries,
            [],
            "Found suspicious mojibake-like characters in text sources:\n" + "\n".join(bad_entries),
        )

    def test_operation_anesthesiologist_strings_are_readable(self):
        root = Path(__file__).resolve().parent.parent
        panel_path = root / "endohelper" / "ui" / "app_ui_protocol_panel_conclusion.py"
        text = panel_path.read_text(encoding="utf-8")

        self.assertIn("Врач-анестезиолог:", text)
        self.assertIn("Введите врача-анестезиолога вручную.", text)
        self.assertNotIn("????-????????????:", text)
        self.assertNotIn("Р’С", text)


if __name__ == "__main__":
    unittest.main()

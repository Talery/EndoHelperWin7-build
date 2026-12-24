import unittest

from endohelper.ui.app import UILoggerMixin


class _FakeText:
    def __init__(self):
        self._text = ""
        self._state = "disabled"

    def configure(self, **kwargs):
        if "state" in kwargs:
            self._state = kwargs["state"]

    def insert(self, index, text, _tag=None):
        if index == "end":
            self._text += str(text or "")

    def see(self, _index):
        return None

    def delete(self, start, end):
        if start == "1.0" and end == "end":
            self._text = ""
            return
        if start == "1.0" and str(end).endswith(".0"):
            try:
                cutoff = int(str(end).split(".", 1)[0]) - 1
            except Exception:
                return
            lines = self._text.splitlines(True)
            self._text = "".join(lines[max(0, cutoff):])

    def get(self, start, end):
        if start != "1.0":
            return ""
        if end == "end":
            return self._text
        if end == "end-1c":
            if not self._text:
                return ""
            if self._text.endswith("\n"):
                return self._text[:-1]
            return self._text
        return ""

    def index(self, index_name):
        if index_name != "end-1c":
            return "1.0"
        if not self._text:
            return "1.0"
        content = self._text[:-1] if self._text.endswith("\n") else self._text
        lines = content.split("\n")
        return f"{len(lines)}.{len(lines[-1])}"


class _DummyLogger(UILoggerMixin):
    def __init__(self, max_lines=500):
        self.status_txt = _FakeText()
        self._log_max_lines = max_lines


class TestUiLoggerMixin(unittest.TestCase):
    def test_log_trims_old_lines(self):
        app = _DummyLogger(max_lines=3)

        for idx in range(6):
            app.log_info(f"line-{idx}")

        self.assertEqual(
            app.get_log_text().splitlines(),
            ["[INFO] line-3", "[INFO] line-4", "[INFO] line-5"],
        )

    def test_clear_log_empties_widget(self):
        app = _DummyLogger()
        app.log_ok("done")

        app.clear_log()

        self.assertEqual(app.get_log_text(), "")


if __name__ == "__main__":
    unittest.main()

class AppLogService:
    def __init__(self, file_logger, max_lines: int = 500):
        self._file_logger = file_logger
        self._max_lines = int(max_lines or 500)

    def _resolve_max_lines(self, max_lines=None) -> int:
        try:
            value = int(self._max_lines if max_lines is None else max_lines)
        except Exception:
            value = 500
        return value

    def trim(self, txt, max_lines=None) -> None:
        if txt is None:
            return
        value = self._resolve_max_lines(max_lines)
        if value <= 0:
            return
        try:
            line_count = int(str(txt.index("end-1c")).split(".")[0])
        except Exception:
            return
        excess = line_count - value
        if excess > 0:
            try:
                txt.delete("1.0", f"{excess + 1}.0")
            except Exception:
                pass

    @staticmethod
    def clear(txt) -> None:
        if txt is None:
            return
        try:
            txt.configure(state="normal")
            txt.delete("1.0", "end")
            txt.configure(state="disabled")
        except Exception:
            pass

    @staticmethod
    def get_text(txt) -> str:
        if txt is None:
            return ""
        try:
            return str(txt.get("1.0", "end-1c") or "")
        except Exception:
            return ""

    def log(self, txt, prefix: str, msg: str, tag: str, level: str, max_lines=None):
        if txt is None:
            return

        line = f"{prefix} {msg}\n"
        txt.configure(state="normal")
        txt.insert("end", line, tag)
        self.trim(txt, max_lines=max_lines)
        txt.see("end")
        txt.configure(state="disabled")

        if level == "error":
            self._file_logger.error("ui.error")
        else:
            self._file_logger.info("ui.status")

import logging
import os
import sys
import tempfile
import unittest

from endohelper.ui.app_utils_logging import _DiagnosticFormatter, setup_file_logger

SECRET_FIO = "Иванов Иван Иванович"
SECRET_NUMBER = "КИП-987654"
SECRET_ERROR = "Ошибка: файл недоступен"
SECRET_PATH = r"C:\Users\patient\Документы\секрет.docx"
SECRETS = (SECRET_FIO, SECRET_NUMBER, SECRET_ERROR, SECRET_PATH)


def _record(msg, args=(), exc_info=None):
    return logging.LogRecord(
        "secret.module", logging.ERROR, SECRET_PATH, 42, msg, args, exc_info, func="leak"
    )


class TestPrivateLog(unittest.TestCase):
    def _assert_clean(self, text):
        for secret in SECRETS:
            self.assertNotIn(secret, text)

    def test_formatter_drops_user_data_from_any_message(self):
        try:
            raise RuntimeError(f"{SECRET_ERROR} {SECRET_PATH}")
        except RuntimeError:
            exc_info = sys.exc_info()
        cases = [
            (f"{SECRET_FIO} {SECRET_NUMBER}", ()),
            (f"{SECRET_FIO} %s", (SECRET_NUMBER,)),
            (f"[preview] {SECRET_FIO} {SECRET_PATH}", ()),
            ("[preview] word connect_ms=%.0f load_ms=%.0f fill_ms=%.0f show_ms=%.0f", SECRETS[:4]),
            ("[preview] word copy_ms=%.0f", (SECRET_NUMBER,)),
            ("[preview] prepare_ms=%.0f open_ms=%.0f", (SECRET_FIO, SECRET_PATH)),
            (f"[word_engine.lifecycle] action=save {SECRET_FIO}", ()),
            ("[word_engine.lifecycle] action=open mode=%s", (SECRET_PATH,)),
            ("[word_engine.lifecycle] action=terminate pid=%s", (SECRET_NUMBER,)),
            (f"[print] stage=word {SECRET_FIO}", ()),
            ("[print] stage=%s", (SECRET_PATH,)),
            ("[ui.worker] op=%s op_id=%s stage=queued", (SECRET_FIO, SECRET_NUMBER)),
            ("[ui.busy] %s op_id=%s", (SECRET_FIO, SECRET_PATH)),
            ("[preview] word connect_ms=%.0f load_ms=%.0f fill_ms=%.0f show_ms=%.0f", (1.0, 2.0, 3.0, 4.0, SECRET_FIO)),
        ]
        formatted = []
        for msg, args in cases:
            formatted.append(_DiagnosticFormatter().format(_record(msg, args)))
        formatted.append(_DiagnosticFormatter().format(_record(f"{SECRET_ERROR} {SECRET_FIO}", exc_info=exc_info)))
        output = "\n".join(formatted)
        self._assert_clean(output)
        self.assertIn("secret.module.leak:42", output)

    def test_file_logger_never_writes_user_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_file = os.path.join(tmp, "private.log")
            logger = setup_file_logger(name="endohelper_private_test", log_file=log_file)
            try:
                logger.info("%s %s", SECRET_FIO, SECRET_NUMBER)
                logger.error(SECRET_ERROR)
                logger.info("[preview] word copy_ms=%.0f", SECRET_PATH)
                logger.info("[word_engine.lifecycle] action=open mode=%s", SECRET_PATH)
                logger.info("[print] stage=%s", SECRET_FIO)
                logger.info("[ui.worker] op=%s op_id=%s stage=error error=%s", SECRET_FIO, SECRET_NUMBER, SECRET_ERROR)
                logger.info("[preview] word copy_ms=1", "extra", SECRET_PATH)
                for handler in logger.handlers:
                    handler.flush()
                with open(log_file, "r", encoding="utf-8") as stream:
                    content = stream.read()
            finally:
                for handler in list(logger.handlers):
                    handler.close()
                    logger.removeHandler(handler)
            self._assert_clean(content)
            self.assertIn("endohelper_private_test.test_file_logger_never_writes_user_data:", content)

    def test_static_templates_keep_technical_metrics_only(self):
        formatter = _DiagnosticFormatter()
        preview = formatter.format(_record(
            "[preview] word connect_ms=%.0f load_ms=%.0f fill_ms=%.0f show_ms=%.0f",
            (1.0, 2.0, 3.0, 4.0),
        ))
        for phase in ("connect_ms=1", "load_ms=2", "fill_ms=3", "show_ms=4"):
            self.assertIn(phase, preview)
        opened = formatter.format(_record("[word_engine.lifecycle] action=open mode=%s", ("fill",)))
        self.assertIn("action=open mode=fill", opened)
        for action in ("start_word", "word_ready", "save", "opened"):
            text = formatter.format(_record(f"[word_engine.lifecycle] action={action}"))
            self.assertIn(f"action={action}", text)
        for stage in ("word", "open_copy", "fill", "dialog", "closed", "copy"):
            text = formatter.format(_record(f"[print] stage={stage}"))
            self.assertIn(f"stage={stage}", text)
        worker = formatter.format(_record("[ui.worker] op=%s op_id=%s stage=done", ("op", 7)))
        self.assertNotIn("op=", worker)
        self.assertIn("secret.module.leak:42", worker)


if __name__ == "__main__":
    unittest.main()

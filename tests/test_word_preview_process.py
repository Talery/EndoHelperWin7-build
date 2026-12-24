import os
import threading
import time
import unittest
from unittest import mock

from endohelper.engines import word_preview_process as preview_module
from endohelper.engines.word_preview_process import WordPreviewProcess


_HANG_EVENT = threading.Event()


def _stub_preview(template_path, fields):
    if template_path.startswith("hang://"):
        _HANG_EVENT.wait(timeout=5.0)
        return
    if template_path.startswith("crash://"):
        os._exit(1)
    if template_path.startswith("fail://"):
        raise RuntimeError("boom {0} {1}".format(template_path, fields))


class _FakeConn:
    def __init__(self, incoming):
        self.incoming = list(incoming)
        self.sent = []
        self.closed = False

    def send(self, message):
        self.sent.append(message)

    def recv(self):
        if not self.incoming:
            raise EOFError()
        return self.incoming.pop(0)

    def close(self):
        self.closed = True


class _ForeignIdConn:
    def __init__(self):
        self.sent = []
        self.closed = False

    def send(self, message):
        self.sent.append(message)

    def poll(self, timeout=None):
        return True

    def recv(self):
        request_id = self.sent[-1][1]
        return ("result", request_id + 100, True, "")

    def close(self):
        self.closed = True


class TestWordPreviewProcess(unittest.TestCase):
    def test_failure_is_sanitized_and_process_is_reused(self):
        process = WordPreviewProcess(timeout=10.0, _preview_func=_stub_preview)
        self.addCleanup(process.close)
        template_path = "fail:///secret/patient-template.docx"
        fields = {"PatientName": "Секретное значение"}

        with self.assertRaises(RuntimeError) as caught:
            process.preview(template_path, fields)
        message = str(caught.exception)
        self.assertNotIn(template_path, message)
        self.assertNotIn(fields["PatientName"], message)

        pid = process._proc.pid
        process.preview("ok://template.docx", fields)
        self.assertEqual(process._proc.pid, pid)

    def test_timeout_reports_unknown_result_and_next_request_works(self):
        process = WordPreviewProcess(timeout=10.0, _preview_func=_stub_preview)
        self.addCleanup(process.close)
        process.preview("ok://template.docx", {"A": "1"})
        template_path = "hang:///secret/timeout-template.docx"
        fields = {"PatientName": "Тайна"}

        process._timeout = 0.3
        started = time.monotonic()
        with self.assertRaises(TimeoutError) as caught:
            process.preview(template_path, fields)
        elapsed = time.monotonic() - started
        process._timeout = 10.0
        message = str(caught.exception)
        self.assertIn("результат неизвестен", message)
        self.assertNotIn(template_path, message)
        self.assertNotIn(fields["PatientName"], message)
        self.assertLess(elapsed, 5.0)

        process.preview("ok://template.docx", fields)

    def test_crash_resets_process_and_next_request_works(self):
        process = WordPreviewProcess(timeout=10.0, _preview_func=_stub_preview)
        self.addCleanup(process.close)
        with self.assertRaises(RuntimeError) as caught:
            process.preview("crash://template.docx", {"A": "1"})
        self.assertIn("завершился", str(caught.exception))

        process.preview("ok://template.docx", {"A": "1"})

    def test_foreign_response_id_resets_channel_without_retry(self):
        process = WordPreviewProcess(timeout=1.0, _preview_func=_stub_preview)
        conn = _ForeignIdConn()
        proc = mock.Mock()
        proc.is_alive.return_value = True
        process._conn = conn
        process._proc = proc
        process._ready = True

        with self.assertRaises(RuntimeError) as caught:
            process.preview("ok://template.docx", {"PatientName": "Секрет"})
        self.assertIn("связь", str(caught.exception))
        self.assertNotIn("Секрет", str(caught.exception))
        self.assertTrue(conn.closed)
        self.assertEqual(len(conn.sent), 1)
        self.assertIsNone(process._conn)
        proc.terminate.assert_called_once()

    def test_cancel_aborts_hung_preview(self):
        process = WordPreviewProcess(timeout=10.0, _preview_func=_stub_preview)
        self.addCleanup(process.close)
        errors = []

        def _run():
            try:
                process.preview("hang://template.docx", {"A": "1"})
            except Exception as exc:
                errors.append(exc)

        worker = threading.Thread(target=_run)
        worker.start()
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and not process._ready:
            time.sleep(0.01)

        process.cancel()
        worker.join(timeout=5.0)
        self.assertFalse(worker.is_alive())
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], RuntimeError)
        self.assertIn("отменён", str(errors[0]))
        self.assertNotIn("hang://template.docx", str(errors[0]))

    def test_child_close_and_eof_finalize_word_cache(self):
        for incoming in (
            [("preview", 1, "ok://template.docx", {"A": "1"}), ("close", 2)],
            [],
        ):
            conn = _FakeConn(incoming)
            preview_func = mock.Mock()
            with mock.patch(
                "endohelper.engines.template_word_com_placeholders.shutdown_word_cache"
            ) as shutdown, mock.patch(
                "endohelper.engines.template_word_com_placeholders._cleanup_registered_preview_dirs"
            ) as cleanup:
                parent = mock.Mock()
                parent.attach_mock(shutdown, "shutdown")
                parent.attach_mock(cleanup, "cleanup")
                preview_module._child_main(conn, preview_func)

            if incoming:
                preview_func.assert_called_once_with("ok://template.docx", {"A": "1"})
                self.assertEqual(
                    conn.sent,
                    [("ready",), ("result", 1, True, ""), ("closed", 2)],
                )
            self.assertTrue(conn.closed)
            self.assertEqual(
                parent.mock_calls,
                [mock.call.shutdown(), mock.call.cleanup()],
            )


if __name__ == "__main__":
    unittest.main()

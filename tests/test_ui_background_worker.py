import threading
import unittest

from endohelper.ui.app_actions import AppActionsMixin
from endohelper.ui.background_worker import UiBackgroundWorker


class _DummyActions(AppActionsMixin):
    def __init__(self):
        self._events = []

    def log_err(self, _msg):
        return None

    def log_info(self, _msg):
        return None

    def log_ok(self, _msg):
        return None

    def _set_busy_state(self, enabled: bool, op_name: str = "", op_id=None):
        self._events.append((enabled, op_name, op_id))


class _FakeWorker:
    def __init__(self):
        self.job = None

    def submit(self, op_name, target, on_success, on_error):
        self.job = (op_name, target, on_success, on_error)
        return 123

    def run_success(self):
        _op_name, target, on_success, _on_error = self.job
        on_success(target())

    def run_error(self, exc):
        _op_name, _target, _on_success, on_error = self.job
        on_error(exc)


class TestUiBackgroundWorkerIntegration(unittest.TestCase):
    def test_cleanup_runs_on_the_thread_that_ran_the_job(self):
        completed = threading.Event()
        job_threads = []
        cleanup_threads = []
        worker = UiBackgroundWorker(
            lambda _delay, callback: callback(),
            on_stop=lambda: cleanup_threads.append(threading.get_ident()),
        )
        worker.start()
        self.addCleanup(worker.stop)
        worker.submit(
            "preview",
            lambda: job_threads.append(threading.get_ident()),
            lambda _value: completed.set(),
            lambda _exc: None,
        )

        self.assertTrue(completed.wait(timeout=2))
        self.assertTrue(worker.stop(timeout=2))
        self.assertEqual(len(job_threads), 1)
        self.assertNotEqual(job_threads[0], threading.get_ident())
        self.assertEqual(cleanup_threads, job_threads)

    def test_run_background_success(self):
        app = _DummyActions()
        app.background_worker = _FakeWorker()
        payload = []

        app._run_background(
            "generate",
            target=lambda: "ok",
            on_success=lambda result: payload.append(("success", result)),
            on_error=lambda exc: payload.append(("error", str(exc))),
        )
        app.background_worker.run_success()

        self.assertEqual(app._events[0], (True, "generate", 123))
        self.assertEqual(app._events[1], (False, "generate", 123))
        self.assertEqual(payload, [("success", "ok")])

    def test_run_background_error(self):
        app = _DummyActions()
        app.background_worker = _FakeWorker()
        payload = []

        app._run_background(
            "preview",
            target=lambda: "ok",
            on_success=lambda result: payload.append(("success", result)),
            on_error=lambda exc: payload.append(("error", str(exc))),
        )
        app.background_worker.run_error(RuntimeError("boom"))

        self.assertEqual(app._events[0], (True, "preview", 123))
        self.assertEqual(app._events[1], (False, "preview", 123))
        self.assertEqual(payload, [("error", "boom")])


if __name__ == "__main__":
    unittest.main()

import contextlib
import io
import json
import unittest
from unittest import mock

from scripts import benchmark_compact as benchmark


try:
    import openpyxl  # noqa: F401
    import ezodf  # noqa: F401
    DEPENDENCIES_AVAILABLE = True
except Exception:
    DEPENDENCIES_AVAILABLE = False


class TestBenchmarkCompact(unittest.TestCase):
    @unittest.skipUnless(DEPENDENCIES_AVAILABLE, "openpyxl/ezodf not available")
    def test_report_contains_only_technical_timings(self):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            exit_code = benchmark.main()

        self.assertEqual(exit_code, 0)
        raw = stream.getvalue()
        report = json.loads(raw)

        self.assertEqual(report["repeats"], benchmark.REPEATS)
        self.assertEqual(report["rows"], benchmark.ROW_COUNT)
        self.assertEqual(set(report["results"]), {"xlsx", "ods"})

        for extension in ("xlsx", "ods"):
            self.assertEqual(
                set(report["results"][extension]),
                {"search", "prepare_fields"},
            )
            for scenario in ("search", "prepare_fields"):
                timings = report["results"][extension][scenario]
                self.assertEqual(
                    set(timings),
                    {"first_ms", "median_ms", "min_ms", "max_ms"},
                )
                for value in timings.values():
                    self.assertIsInstance(value, (int, float))
                    self.assertGreaterEqual(value, 0)
                self.assertGreaterEqual(timings["median_ms"], timings["min_ms"])
                self.assertLessEqual(timings["median_ms"], timings["max_ms"])

        self.assertNotIn("/", raw)
        self.assertNotIn("\\", raw)
        self.assertNotIn(".xlsx", raw)
        self.assertNotIn(".ods", raw)
        self.assertNotIn(".docx", raw)
        for forbidden in (
            "Синтетический",
            "Пациент",
            "Врач",
            "Аппарат",
            "Адрес",
            "Отделение",
            "Медсестра",
            str(benchmark.PROJECT_ROOT),
        ):
            self.assertNotIn(forbidden, raw)

    def test_first_measurement_is_excluded_from_aggregates(self):
        durations_ms = [100.0, 10.0, 30.0, 20.0, 50.0, 40.0]
        ticks = []
        now = 0.0
        for duration in durations_ms:
            ticks.append(now)
            now += duration / 1000.0
            ticks.append(now)
        seen = []
        token = object()

        with mock.patch.object(benchmark.time, "perf_counter", side_effect=ticks):
            timings = benchmark.measure(lambda: token, seen.append)

        self.assertEqual(seen, [token] * 6)
        self.assertEqual(timings["first_ms"], 100.0)
        self.assertEqual(timings["median_ms"], 30.0)
        self.assertEqual(timings["min_ms"], 10.0)
        self.assertEqual(timings["max_ms"], 50.0)


if __name__ == "__main__":
    unittest.main()

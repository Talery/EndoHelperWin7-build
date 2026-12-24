import datetime
import unittest

from endohelper.utils import (
    is_blank,
    format_date_dd_mm_yyyy,
    apply_replacement,
    make_output_filename,
)


class TestUtils(unittest.TestCase):
    def test_is_blank(self):
        self.assertTrue(is_blank(None))
        self.assertTrue(is_blank(""))
        self.assertTrue(is_blank("   "))
        self.assertTrue(is_blank("NaN"))
        self.assertTrue(is_blank("nat"))
        self.assertFalse(is_blank("0"))
        self.assertFalse(is_blank(0))

    def test_format_date_dd_mm_yyyy(self):
        self.assertEqual(format_date_dd_mm_yyyy(None), "")
        self.assertEqual(format_date_dd_mm_yyyy("NaT"), "")
        self.assertEqual(
            format_date_dd_mm_yyyy(datetime.date(2024, 1, 2)),
            "02.01.2024",
        )
        self.assertEqual(
            format_date_dd_mm_yyyy(datetime.datetime(2024, 1, 2, 5, 6, 7)),
            "02.01.2024",
        )
        self.assertEqual(
            format_date_dd_mm_yyyy("1995-08-31 00:00:00"),
            "31.08.1995",
        )
        self.assertEqual(
            format_date_dd_mm_yyyy("2024-01-02"),
            "02.01.2024",
        )

    def test_apply_replacement(self):
        mapping = {"A": "B"}
        self.assertEqual(apply_replacement("A", mapping), "B")
        self.assertEqual(apply_replacement("a", mapping), "a")
        self.assertEqual(apply_replacement("", mapping), "")
        self.assertEqual(apply_replacement(None, mapping), "")

    def test_make_output_filename(self):
        data = {
            "\u0424\u0418\u041e": "Ivanov:Test",
            "\u2116": "12/3",
        }
        # Forbidden characters like ":" and "/" are removed.
        expected = "IvanovTest \u2116123.docx"
        self.assertEqual(make_output_filename(data), expected)


if __name__ == "__main__":
    unittest.main()

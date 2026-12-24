import unittest

from endohelper.engines.placeholders import (
    apply_placeholders,
    extract_placeholder_keys,
    normalize_fields,
)


class TestPlaceholders(unittest.TestCase):
    def test_normalize_fields(self):
        fields = {"A": 1, "B": None}
        norm = normalize_fields(fields)
        self.assertEqual(norm["A"], "1")
        self.assertEqual(norm["B"], "")

    def test_apply_placeholders(self):
        text = "Hello {{Name}}!"
        fields = {"Name": "World"}
        self.assertEqual(apply_placeholders(text, fields), "Hello World!")

    def test_apply_placeholders_square_brackets(self):
        text = "Hello [[Name]]!"
        fields = {"Name": "World"}
        self.assertEqual(apply_placeholders(text, fields), "Hello World!")

    def test_extract_placeholder_keys(self):
        text = "A={{Alpha}}; B=[[Beta]]; A2={{Alpha}}"
        self.assertEqual(extract_placeholder_keys(text), {"Alpha", "Beta"})


if __name__ == "__main__":
    unittest.main()

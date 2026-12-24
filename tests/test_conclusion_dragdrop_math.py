import unittest

from endohelper.ui import conclusion_dragdrop_math


class TestConclusionDragDropMath(unittest.TestCase):
    def test_drag_label_keeps_short_value(self):
        self.assertEqual(conclusion_dragdrop_math.drag_label("  abc  "), "abc")

    def test_drag_label_truncates_long_value(self):
        value = "x" * 80
        out = conclusion_dragdrop_math.drag_label(value, max_len=10)
        self.assertEqual(out, "xxxxxxxxx…")

    def test_item_index_for_offset(self):
        spans = [(0, 10, "a"), (12, 20, "b"), (22, 30, "c")]
        self.assertIsNone(conclusion_dragdrop_math.item_index_for_offset([], 5))
        self.assertEqual(conclusion_dragdrop_math.item_index_for_offset(spans, -5), 0)
        self.assertEqual(conclusion_dragdrop_math.item_index_for_offset(spans, 11), 1)
        self.assertEqual(conclusion_dragdrop_math.item_index_for_offset(spans, 50), 2)

    def test_insert_index_for_offset(self):
        spans = [(0, 10, "a"), (12, 20, "b"), (22, 30, "c")]
        self.assertEqual(conclusion_dragdrop_math.insert_index_for_offset([], 5), 0)
        self.assertEqual(conclusion_dragdrop_math.insert_index_for_offset(spans, -1), 0)
        self.assertEqual(conclusion_dragdrop_math.insert_index_for_offset(spans, 0), 0)
        self.assertEqual(conclusion_dragdrop_math.insert_index_for_offset(spans, 10), 1)
        self.assertEqual(conclusion_dragdrop_math.insert_index_for_offset(spans, 13), 1)
        self.assertEqual(conclusion_dragdrop_math.insert_index_for_offset(spans, 21), 2)
        self.assertEqual(conclusion_dragdrop_math.insert_index_for_offset(spans, 31), 3)


if __name__ == "__main__":
    unittest.main()

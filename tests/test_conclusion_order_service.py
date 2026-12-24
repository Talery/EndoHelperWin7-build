import unittest

from endohelper.core.services.conclusion_order_service import (
    apply_conclusion_priority,
    build_priority_map_from_order,
    join_conclusion_items,
    sanitize_priority_map,
    split_conclusion_items,
    split_conclusion_items_with_spans,
)


class TestConclusionOrderService(unittest.TestCase):
    def test_split_items_and_join_roundtrip(self):
        text = "Атрофия. Гастрит! Дуоденит?"
        items = split_conclusion_items(text)
        self.assertEqual(items, ["Атрофия", "Гастрит", "Дуоденит"])
        self.assertEqual(join_conclusion_items(items), "Атрофия. Гастрит. Дуоденит.")

    def test_split_items_with_spans_preserves_offsets_for_leading_spaces(self):
        text = "  Атрофия. Гастрит."
        spans = split_conclusion_items_with_spans(text)
        self.assertEqual(len(spans), 2)
        self.assertEqual(spans[0][0], 0)
        self.assertEqual(spans[1][0], 10)
        self.assertEqual(spans[0][2], "Атрофия")
        self.assertEqual(spans[1][2], "Гастрит")

    def test_sanitize_priority_map_normalizes_keys_and_values(self):
        data = {" Атрофия. ": "2", "Гастрит": 0, "bad": -1, "x": "not-int"}
        self.assertEqual(sanitize_priority_map(data), {"атрофия": 2, "гастрит": 0})

    def test_apply_priority_orders_known_items_and_keeps_unknown_tail_order(self):
        ordered = apply_conclusion_priority(
            ["Атрофия", "Гастрит", "Гиперемия"],
            {"гастрит": 0, "атрофия": 1},
        )
        self.assertEqual(ordered, ["Гастрит", "Атрофия", "Гиперемия"])

    def test_build_priority_map_from_order_deduplicates(self):
        result = build_priority_map_from_order(["Гастрит", "Атрофия", "Гастрит"])
        self.assertEqual(result, {"гастрит": 0, "атрофия": 1})


if __name__ == "__main__":
    unittest.main()

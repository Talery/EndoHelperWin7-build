import unittest

from endohelper.ui.editors.preview import RenderedPreview, render_preview_text


class TestEditorPreview(unittest.TestCase):
    def test_render_preview_text_replaces_known_and_reports_missing(self):
        rendered = render_preview_text(
            "A [X] B {Y} C [X]",
            {"x": "10"},
        )

        self.assertIsInstance(rendered, RenderedPreview)
        self.assertEqual(rendered.text, "A 10 B {Y} C 10")
        self.assertEqual(rendered.missing_keys, ("Y",))
        self.assertEqual(len(rendered.missing_spans), 1)
        start, end = rendered.missing_spans[0]
        self.assertEqual(rendered.text[start:end], "{Y}")

    def test_render_preview_text_is_case_insensitive(self):
        rendered = render_preview_text(
            "[Doctor] / {NURSE}",
            {"doctor": "Иванов", "nurse": "Петрова"},
        )
        self.assertEqual(rendered.text, "Иванов / Петрова")
        self.assertEqual(rendered.missing_keys, ())
        self.assertEqual(rendered.missing_spans, ())

    def test_render_preview_text_treats_blank_value_as_missing(self):
        rendered = render_preview_text(
            "[X] {X} [Y]",
            {"x": "   ", "y": "1"},
        )
        self.assertEqual(rendered.text, "[X] {X} 1")
        self.assertEqual(rendered.missing_keys, ("X",))
        self.assertEqual(len(rendered.missing_spans), 2)

    def test_render_preview_text_without_placeholders(self):
        rendered = render_preview_text(
            "plain text",
            {"x": "1"},
        )
        self.assertEqual(rendered.text, "plain text")
        self.assertEqual(rendered.missing_keys, ())
        self.assertEqual(rendered.missing_spans, ())


if __name__ == "__main__":
    unittest.main()

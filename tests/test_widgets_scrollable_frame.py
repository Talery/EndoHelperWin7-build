import unittest
from types import SimpleNamespace
from unittest import mock

from endohelper.ui.widgets import ScrollableFrame


class _FakeCanvas:
    def __init__(self):
        self._yview = (0.2, 0.8)
        self.scroll_calls = []

    def yview(self):
        return self._yview

    def yview_scroll(self, steps, units):
        self.scroll_calls.append((steps, units))


class _FakeText:
    def __init__(self, yview_range):
        self._yview_range = tuple(yview_range)

    def yview(self):
        return self._yview_range


class _DummyScrollable:
    _text_can_scroll_in_direction = ScrollableFrame._text_can_scroll_in_direction

    def __init__(self):
        self.canvas = _FakeCanvas()
        self._block_up_scroll_predicate = None
        self.hints_refresh_calls = 0

    def _is_from_scroll_region(self, _widget):
        return True

    def _refresh_scroll_hints(self):
        self.hints_refresh_calls += 1


class TestScrollableFrameMouseWheel(unittest.TestCase):
    def test_text_without_internal_scroll_falls_back_to_outer_canvas(self):
        frame = _DummyScrollable()
        event = SimpleNamespace(widget=_FakeText((0.0, 1.0)), delta=-120)

        with mock.patch("endohelper.ui.widgets.tk.Text", _FakeText):
            result = ScrollableFrame._on_mousewheel(frame, event)

        self.assertEqual(result, "break")
        self.assertEqual(frame.canvas.scroll_calls, [(1, "units")])

    def test_text_with_internal_scroll_does_not_force_outer_canvas_scroll(self):
        frame = _DummyScrollable()
        event = SimpleNamespace(widget=_FakeText((0.0, 0.6)), delta=-120)

        with mock.patch("endohelper.ui.widgets.tk.Text", _FakeText):
            result = ScrollableFrame._on_mousewheel(frame, event)

        self.assertIsNone(result)
        self.assertEqual(frame.canvas.scroll_calls, [])


if __name__ == "__main__":
    unittest.main()

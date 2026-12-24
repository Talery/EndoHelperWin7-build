import tkinter as tk
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from endohelper.ui.conclusion_dragdrop import ConclusionDragDropMixin


class Gestures(ConclusionDragDropMixin):
    def __init__(self, widget, hint):
        self.txt_conclusion = widget
        self.conclusion_dragdrop_hint_var = hint
        self._save_settings_prefer_debounced = Mock()

    def _get_text(self, widget):
        return widget.get("1.0", "end-1c")

    def _set_text(self, widget, text):
        widget.replace("1.0", "end-1c", text)


class TestGestures(unittest.TestCase):
    def setUp(self):
        self.raw = "Первый?\n  Размер 0.4 см! Третий."
        self.txt = Mock()
        self.txt.get.return_value = self.raw
        self.txt.winfo_width.return_value = 500
        self.txt.winfo_height.return_value = 90
        self.txt.bbox.return_value = (0, 0, 500, 90)
        self.txt.yview.return_value = (0, 1)
        self.hint = Mock()
        self.hint.get.return_value = "Подсказка"
        self.ui = Gestures(self.txt, self.hint)
        self.ui._conclusion_offset_from_event = lambda e: e.x
        self.ui._show_conclusion_drop_indicator = Mock()

    def event(self, x, y=30):
        return SimpleNamespace(widget=self.txt, x=x, y=y, x_root=x, y_root=y, state=0)

    def test_hover_does_not_change_hint_or_repaint_same_item(self):
        for x in (1, 2, 4, 12, 14):
            self.ui._on_conclusion_mouse_move(self.event(x))
        self.hint.set.assert_not_called()
        self.assertEqual(self.txt.tag_add.call_count, 2)

    def test_move_to_neighbor_and_keep_formatting(self):
        self.ui._on_conclusion_mouse_down(self.event(1))
        self.assertEqual(self.ui._on_conclusion_mouse_drag(self.event(4)), "break")
        self.ui._on_conclusion_mouse_drag(self.event(11))
        self.ui._on_conclusion_mouse_up(self.event(11))
        self.txt.replace.assert_called_once_with("1.0", "end-1c", "Размер 0.4 см!\n  Первый? Третий.")
        self.assertEqual(self.ui.conclusion_item_priority, {"размер 0.4 см": 0, "первый": 1, "третий": 2})
        self.ui._save_settings_prefer_debounced.assert_called_once()

    def test_move_last_to_first(self):
        self.ui._on_conclusion_mouse_down(self.event(26))
        self.ui._on_conclusion_mouse_drag(self.event(5))
        self.ui._on_conclusion_mouse_up(self.event(5))
        self.txt.replace.assert_called_once_with("1.0", "end-1c", "Третий.\n  Первый? Размер 0.4 см!")

    def test_cancel_outside_or_after_change(self):
        for reason in ("outside", "changed", "escape", "same", "click"):
            self.txt.get.return_value = self.raw
            self.ui._on_conclusion_mouse_down(self.event(1))
            if reason != "click":
                self.ui._on_conclusion_mouse_drag(self.event(27))
            if reason == "changed":
                self.txt.get.return_value = "Другой текст. Ещё текст."
            if reason == "escape":
                self.ui._cancel_conclusion_drag()
            self.ui._on_conclusion_mouse_up(self.event(
                1 if reason == "same" else 27, -2 if reason == "outside" else 30))
            self.assertIsNone(self.ui._conclusion_drag_ctx)
            self.txt.replace.assert_not_called()
            self.ui._save_settings_prefer_debounced.assert_not_called()

    def test_shift_selection_and_operation(self):
        e = self.event(1)
        e.state = 1
        self.ui._on_conclusion_mouse_down(e)
        self.assertIsNone(self.ui._conclusion_drag_ctx)
        self.ui._is_operation_mode = lambda: True
        self.ui._on_conclusion_mouse_down(self.event(1))
        self.assertIsNone(self.ui._conclusion_drag_ctx)


class TestTkGestures(unittest.TestCase):
    def test_drag_on_wrapped_text_and_undo(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(root.destroy)
        txt = tk.Text(root, width=23, height=6, wrap="word", undo=True)
        txt.pack()
        hint = tk.StringVar(root)
        tk.Label(root, textvariable=hint, wraplength=230).pack()
        ui = Gestures(txt, hint)
        first = "Очень длинный первый пункт с переносом строки."
        txt.insert("1.0", first + " Второй. Третий.")
        txt.edit_reset()
        ui.bind_conclusion_dragdrop()
        root.update()
        initial = hint.get(), txt.winfo_rooty(), root.winfo_height()

        def send(sequence, index):
            x, y, w, h = txt.bbox(index)
            txt.event_generate(sequence, x=x + w // 2, y=y + h // 2)
            root.update()

        send("<Motion>", "1.1")
        self.assertEqual(initial, (hint.get(), txt.winfo_rooty(), root.winfo_height()))
        send("<ButtonPress-1>", "1.1")
        send("<B1-Motion>", "end-5c")
        self.assertFalse(txt.tag_ranges("sel"))
        send("<ButtonRelease-1>", "end-5c")
        self.assertEqual(ui._get_text(txt), "Второй. Третий. " + first)
        self.assertFalse(txt.tag_ranges(ui._CONCLUSION_DRAG_ACTIVE_TAG))
        txt.edit_undo()
        self.assertEqual(ui._get_text(txt), first + " Второй. Третий.")

    def test_compact_settings_menu_is_not_attached_twice(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(root.destroy)
        from endohelper.ui.menu_controller import MenuController

        root._compact = SimpleNamespace()
        root.shorten_fio_in_log_var = tk.BooleanVar(root)
        root.conclusion_dragdrop_enabled_var = tk.BooleanVar(root)
        for name in ("open_protocol_editor", "open_settings_hub", "show_current_paths",
                     "open_default_save_dir", "on_toggle_shorten_logs", "on_toggle_conclusion_dragdrop",
                     "open_help_manual"):
            setattr(root, name, Mock())
        controller = MenuController(root)
        with patch.object(MenuController, "_bind_app_hotkeys") as bind_keys, \
                patch.object(MenuController, "_rebuild_base_section_menu"):
            controller.build_menu()
            self.assertFalse(root.cget("menu"))
            self.assertGreater(root._compact.settings_menu.index("end"), 0)
            bind_keys.assert_called_once()
            root._compact = None
            controller.build_menu()
            self.assertTrue(root.cget("menu"))

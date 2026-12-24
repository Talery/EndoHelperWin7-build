import tkinter as tk
import unittest

from endohelper.ui.compact_editor import ProtocolEditor


class TestCompactEditor(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.root.destroy)
        self.root.withdraw()
        self.changed = []
        self.editor = ProtocolEditor(self.root, self.changed.append)
        self.editor.show_sections({"a": "Первый", "b": "Второй", "c": "Третий"})
        self.editor.write("a", "Один")
        self.editor.write("b", "Два")
        self.editor.write("c", "Три")

    def test_multiline_and_adjacent_deletions(self):
        w = self.editor
        w.insert("b_start", "Строка\n")
        w.insert("b_end", "!")
        w.delete("b_start -1c", "b_start")
        w.delete("b_end", "c_start")
        self.assertEqual(w.read("b"), "Строка\nДва!")
        self.assertEqual(w.read("a"), "Один")
        self.assertEqual(w.read("c"), "Три")
        self.assertIn("Второй.", w.get("1.0", "end"))
        self.assertEqual(set(self.changed), {"b"})

    def test_empty_section_and_replacement(self):
        w = self.editor
        w.delete("b_start", "b_end")
        self.assertEqual(w.read("b"), "")
        w.insert("b_start", "Две\nстроки")
        w.write("c", "Изменение")
        self.assertEqual(w.read("b"), "Две\nстроки")
        self.assertEqual(w.read("c"), "Изменение")
        self.assertEqual(w.read("a"), "Один")

    def test_undo_and_switch(self):
        w = self.editor
        w.insert("b_end", "!")
        w.edit_undo()
        self.assertEqual(w.read("b"), "Два")
        w.show_sections({"b": "Новый профиль"})
        self.assertNotIn("Один", w.get("1.0", "end"))
        self.assertEqual(w.read("a"), "")
        self.assertEqual(w.read("b"), "")
        w.write("b", "Новый текст")
        self.assertEqual(w.read("b"), "Новый текст")

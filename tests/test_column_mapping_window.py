import tkinter as tk
import unittest

from endohelper.ui.windows_column_mapping import ColumnMappingWindow


HEADERS = [
    "М/с", "Дата рождения", "ФИО", "номер исследования",
    "Врач", "Дата исследования",
]


class JournalColumnsWindowTest(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.root.destroy)

    def test_background_headers_keep_edits_and_start_cells(self):
        saved = []
        win = ColumnMappingWindow(
            self.root, [], {}, {"nurse": "A2"},
            on_save=lambda mapping, cells: saved.append((mapping, cells)),
        )
        win._vars["doctor"].set("Исполнитель")
        win.set_headers(HEADERS + ["Исполнитель"])
        self.assertEqual(win._vars["study_no"].get(), "номер исследования")
        self.assertEqual(win._vars["doctor"].get(), "Исполнитель")
        self.assertEqual(win._vars["nurse"].get(), "Медсестра")
        win._save()
        self.assertEqual(saved[0][0]["doctor"], "Исполнитель")
        self.assertEqual(saved[0][1]["nurse"], "A2")

    def test_duplicate_warning_tracks_manual_choice(self):
        win = ColumnMappingWindow(self.root, HEADERS + ["М/с"], {})
        self.assertIn("Медсестра", win._warning_var.get())
        win._cell_vars["nurse"].set("A2")
        self.assertNotIn("Медсестра", win._warning_var.get())
        win._reset_defaults()
        self.assertIn("Медсестра", win._warning_var.get())
        self.assertEqual(win._vars["date"].get(), "Дата исследования")

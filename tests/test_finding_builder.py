"""Проверка правки и повторного открытия форм в конструкторе Tk."""
import tempfile
import tkinter as tk
import unittest
from functools import partial
from pathlib import Path
from unittest.mock import patch

from endohelper.core.finding_forms import load_forms, save_forms
from endohelper.ui.finding_builder import FindingBuilder


class FindingBuilderTest(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(self.root.destroy)
        self.root.update()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = tmp.name
        dialogs = patch("endohelper.ui.finding_builder.messagebox")
        self.dialogs = dialogs.start()
        self.addCleanup(dialogs.stop)

    def _open(self, forms):
        save = partial(save_forms, self.directory, "gastroscopy")
        return FindingBuilder(self.root, {"esophagus": "Пищевод"}, forms, {}, save)

    def _save(self, builder):
        builder.save()
        self.dialogs.showwarning.assert_not_called()
        self.dialogs.showerror.assert_not_called()
        self.assertFalse(builder.winfo_exists())
        return load_forms(self.directory, "gastroscopy")

    def test_edit_choice_preview_and_reopen(self):
        builder = self._open({})
        builder.add_form()
        builder.name_var.set("Наблюдение")
        builder.add_field()
        builder.label_var.set("Отдел")
        self.assertEqual(builder.key_var.get(), "otdel")
        builder.key_var.set("site")
        builder.label_var.set("Локализация")
        builder.type_var.set("Список выбора")
        builder.options_var.set(" Верх ; Низ ; ")
        builder.required_var.set(True)
        builder.insert_field_token()
        builder.concl_text.insert("end", "Выбран [site].")
        self.root.update()
        self.assertEqual(builder.preview_desc.get("1.0", "end-1c"), "Верх")
        self.assertEqual(builder.preview_concl.get("1.0", "end-1c"), "Выбран Верх.")

        builder = self._open(self._save(builder))
        self.assertEqual(builder.name_var.get(), "Наблюдение")
        self.assertEqual(builder.key_var.get(), "site")
        self.assertTrue(builder.required_var.get())
        builder.name_var.set("Участок")
        builder.options_var.set("Середина; Низ")
        self.assertEqual(builder.preview_concl.get("1.0", "end-1c"), "Выбран Середина.")
        forms = self._save(builder)["esophagus"]
        self.assertEqual(list(forms), ["Участок"])
        self.assertEqual(forms["Участок"]["fields"][0]["options"], ["Середина", "Низ"])

    def test_cancel_discards_only_unsaved_edits(self):
        builder = self._open({})
        builder.add_example()
        original = self._save(builder)
        source = load_forms(self.directory, "gastroscopy")
        builder = self._open(source)
        builder.label_var.set("Черновик")
        builder.desc_text.insert("end", " Правка.")
        self.dialogs.askyesno.side_effect = [False, True]
        builder.cancel()
        self.assertTrue(builder.winfo_exists())
        self.assertEqual(builder.label_var.get(), "Черновик")
        builder.cancel()
        self.assertFalse(builder.winfo_exists())
        self.assertEqual(source, original)
        self.assertEqual(load_forms(self.directory, "gastroscopy"), original)

    def test_copy_gastro_form_preserves_all_settings(self):
        texts = Path(__file__).resolve().parents[1] / "scripts" / "gastro_profile"
        original = load_forms(str(texts), "gastroscopy")
        builder = self._open(original)
        name = "Эрозивный эзофагит"
        index = builder.form_list.get(0, "end").index(name)
        builder.form_list.selection_clear(0, "end")
        builder.form_list.selection_set(index)
        # На Windows виртуальное событие может потеряться до показа окна.
        builder._on_form_selected()
        self.assertEqual(builder.name_var.get(), name)
        builder.copy_form()
        builder.name_var.set("Моя копия")
        saved = self._save(builder)
        copied = saved["esophagus"].pop("Моя копия")
        self.assertEqual(copied, original["esophagus"][name])
        self.assertEqual(saved, original)

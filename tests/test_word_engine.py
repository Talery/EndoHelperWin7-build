import unittest
from unittest import mock

import endohelper.word.engine_word as word_engine


class _FakeTemplateEngine:
    def __init__(self):
        self.calls = []

    def fill(self, template_path, out_path, fields):
        self.calls.append(("fill", template_path, out_path, fields))

    def preview(self, template_path, fields):
        self.calls.append(("preview", template_path, fields))

    def print_dialog(self, file_path):
        self.calls.append(("print_dialog", file_path))


class TestWordEngine(unittest.TestCase):
    def test_choose_engine_by_path_uses_registry(self):
        sentinel = object()
        with mock.patch("endohelper.word.engine_word.get_template_engine", return_value=sentinel) as get_engine:
            chosen = word_engine._choose_engine_by_path("tpl.docx")
        self.assertIs(chosen, sentinel)
        get_engine.assert_called_once_with("tpl.docx")

    def test_fill_template_word_calls_engine_fill(self):
        engine = _FakeTemplateEngine()
        with mock.patch("endohelper.word.engine_word._choose_engine_by_path", return_value=engine):
            word_engine.fill_template_word("tpl.docx", "out.docx", {"A": "1"})
        self.assertEqual(engine.calls, [("fill", "tpl.docx", "out.docx", {"A": "1"})])

    def test_fill_template_word_wraps_word_dispatch_error(self):
        engine = _FakeTemplateEngine()

        def _raise_dispatch(*_args, **_kwargs):
            raise RuntimeError("Dispatch error: Word.Application")

        engine.fill = _raise_dispatch
        with mock.patch("endohelper.word.engine_word._choose_engine_by_path", return_value=engine):
            with self.assertRaisesRegex(RuntimeError, "Не удалось запустить Microsoft Word"):
                word_engine.fill_template_word("tpl.docx", "out.docx", {"A": "1"})

    def test_fill_template_word_wraps_class_not_registered_error(self):
        engine = _FakeTemplateEngine()

        def _raise_not_registered(*_args, **_kwargs):
            raise RuntimeError("Class not registered")

        engine.fill = _raise_not_registered
        with mock.patch("endohelper.word.engine_word._choose_engine_by_path", return_value=engine):
            with self.assertRaisesRegex(RuntimeError, "Не удалось запустить Microsoft Word"):
                word_engine.fill_template_word("tpl.docx", "out.docx", {"A": "1"})

    def test_fill_template_word_re_raises_non_com_errors(self):
        engine = _FakeTemplateEngine()

        def _raise_other(*_args, **_kwargs):
            raise ValueError("boom")

        engine.fill = _raise_other
        with mock.patch("endohelper.word.engine_word._choose_engine_by_path", return_value=engine):
            with self.assertRaisesRegex(ValueError, "boom"):
                word_engine.fill_template_word("tpl.docx", "out.docx", {"A": "1"})

    def test_preview_template_word_calls_engine_preview(self):
        engine = _FakeTemplateEngine()
        with mock.patch("endohelper.word.engine_word._choose_engine_by_path", return_value=engine):
            word_engine.preview_template_word("tpl.odt", {"A": "1"})
        self.assertEqual(engine.calls, [("preview", "tpl.odt", {"A": "1"})])

    def test_preview_template_word_wraps_word_dispatch_error(self):
        engine = _FakeTemplateEngine()

        def _raise_dispatch(*_args, **_kwargs):
            raise RuntimeError("Word.Application.Documents")

        engine.preview = _raise_dispatch
        with mock.patch("endohelper.word.engine_word._choose_engine_by_path", return_value=engine):
            with self.assertRaisesRegex(RuntimeError, "Microsoft Word"):
                word_engine.preview_template_word("tpl.docx", {"A": "1"})

    def test_print_dialog_for_file_calls_engine_print_dialog(self):
        engine = _FakeTemplateEngine()
        with mock.patch("endohelper.word.engine_word._choose_engine_by_path", return_value=engine):
            word_engine.print_dialog_for_file("out.docx")
        self.assertEqual(engine.calls, [("print_dialog", "out.docx")])


if __name__ == "__main__":
    unittest.main()

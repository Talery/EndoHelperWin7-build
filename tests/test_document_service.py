import unittest
from unittest import mock

from endohelper.core.services.document_service import (
    _supports_named_fill_call,
    fill_template_document,
    preview_template_document,
    print_document_with_dialog,
)


class TestDocumentService(unittest.TestCase):
    def test_supports_named_fill_call(self):
        def named_compatible(template_path, output_path, fields):
            return None

        def positional(template, output, data):
            return None

        def named_only(*, template_path, output_path, fields):
            return None

        self.assertTrue(_supports_named_fill_call(named_compatible))
        self.assertFalse(_supports_named_fill_call(positional))
        self.assertTrue(_supports_named_fill_call(named_only))

    def test_fill_template_document_positional_call(self):
        calls = []

        def fill_fn(template, output, data):
            calls.append((template, output, data))

        fill_template_document("tpl.docx", "out.docx", {"A": "1"}, fill_func=fill_fn)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0], ("tpl.docx", "out.docx", {"A": "1"}))

    def test_fill_template_document_fallback_to_named_call(self):
        calls = []

        def fill_fn(*args, **kwargs):
            if args and not kwargs:
                raise TypeError("named-only")
            calls.append((args, kwargs))

        with mock.patch("endohelper.core.services.document_service._supports_named_fill_call", return_value=None):
            fill_template_document("tpl.docx", "out.docx", {"A": "1"}, fill_func=fill_fn)
        self.assertEqual(len(calls), 1)
        self.assertEqual(
            calls[0][1],
            {"template_path": "tpl.docx", "output_path": "out.docx", "fields": {"A": "1"}},
        )

    def test_fill_template_document_does_not_swallow_internal_type_error(self):
        def fill_fn(template_path, output_path, fields):
            raise TypeError("inner-error")

        with self.assertRaisesRegex(TypeError, "inner-error"):
            fill_template_document("tpl.docx", "out.docx", {"A": "1"}, fill_func=fill_fn)

    def test_fill_template_document_default_import_path(self):
        with mock.patch("endohelper.word.engine_word.fill_template_word") as fill_mock:
            fill_template_document("tpl.docx", "out.docx", {"A": "1"})
        fill_mock.assert_called_once_with(template_path="tpl.docx", output_path="out.docx", fields={"A": "1"})

    def test_preview_template_document(self):
        calls = []

        def preview_fn(*args):
            calls.append(args)

        preview_template_document("tpl.docx", {"A": "1"}, preview_func=preview_fn)
        self.assertEqual(calls, [("tpl.docx", {"A": "1"})])

    def test_preview_template_document_default_import_path(self):
        with mock.patch("endohelper.word.engine_word.preview_template_word") as preview_mock:
            preview_template_document("tpl.docx", {"A": "1"})
        preview_mock.assert_called_once_with("tpl.docx", {"A": "1"})

    def test_print_document_with_dialog(self):
        calls = []

        def print_fn(path):
            calls.append(path)

        print_document_with_dialog("x.docx", print_func=print_fn)
        self.assertEqual(calls, ["x.docx"])

    def test_print_document_with_dialog_default_import_path(self):
        with mock.patch("endohelper.word.engine_word.print_dialog_for_file") as print_mock:
            print_document_with_dialog("x.docx")
        print_mock.assert_called_once_with("x.docx")


if __name__ == "__main__":
    unittest.main()

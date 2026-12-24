import io
import os
import tempfile
import unittest
import zipfile
from types import SimpleNamespace
from unittest import mock

from endohelper.core.services.document_service import print_template_with_dialog
from endohelper.engines.template_odt_placeholders import OdtPlaceholderEngine, _load_in_writer


def _make_minimal_odt(path: str, content_xml: str) -> None:
    # Minimal ODT structure for our replacement test.
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("content.xml", content_xml)
        zf.writestr("mimetype", "application/vnd.oasis.opendocument.text")


class TestOdtEngine(unittest.TestCase):
    def test_writer_uses_memory_stream_and_prints_only_its_document(self):
        manager = mock.Mock()
        pipe, desktop, dispatcher = mock.Mock(), mock.Mock(), mock.Mock()
        manager.createInstance.side_effect = {
            "com.sun.star.io.Pipe": pipe,
            "com.sun.star.frame.Desktop": desktop,
            "com.sun.star.frame.DispatchHelper": dispatcher,
        }.__getitem__
        manager.Bridge_GetStruct.side_effect = lambda name: SimpleNamespace()
        self.assertTrue(_load_in_writer(manager, b"example", True))
        pipe.writeBytes.assert_called_once_with(b"example")
        pipe.closeOutput.assert_called_once_with()
        url, target, flags, options = desktop.loadComponentFromURL.call_args.args
        self.assertEqual((url, target, flags), ("private:stream", "_blank", 0))
        values = {item.Name: item.Value for item in options}
        self.assertIs(values["InputStream"], pipe)
        self.assertFalse(values["PickListEntry"])
        self.assertTrue(values["AsTemplate"])
        doc = desktop.loadComponentFromURL.return_value
        frame = doc.getCurrentController.return_value.getFrame.return_value
        dispatcher.executeDispatch.assert_called_once_with(frame, ".uno:Print", "", 0, ())

    def test_fill_replaces_placeholders(self):
        with tempfile.TemporaryDirectory() as tmp:
            tpl = os.path.join(tmp, "template.odt")
            out = os.path.join(tmp, "out.odt")
            _make_minimal_odt(tpl, "Hello {{Name}}!")

            engine = OdtPlaceholderEngine()
            engine.fill(tpl, out, {"Name": "World"})

            with zipfile.ZipFile(out, "r") as zf:
                content = zf.read("content.xml").decode("utf-8", errors="replace")
            self.assertEqual(content, "Hello World!")

    def test_fill_raises_for_missing_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "out.odt")
            engine = OdtPlaceholderEngine()
            with self.assertRaises(FileNotFoundError):
                engine.fill(os.path.join(tmp, "missing.odt"), out, {"Name": "World"})

    def test_fill_raises_for_non_zip_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            tpl = os.path.join(tmp, "template.odt")
            out = os.path.join(tmp, "out.odt")
            with open(tpl, "w", encoding="utf-8") as f:
                f.write("not-a-zip")

            engine = OdtPlaceholderEngine()
            with self.assertRaisesRegex(ValueError, "zip"):
                engine.fill(tpl, out, {"Name": "World"})

    def test_fill_raises_when_content_xml_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tpl = os.path.join(tmp, "template.odt")
            out = os.path.join(tmp, "out.odt")
            with zipfile.ZipFile(tpl, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("mimetype", "application/vnd.oasis.opendocument.text")

            engine = OdtPlaceholderEngine()
            with self.assertRaisesRegex(ValueError, "content.xml"):
                engine.fill(tpl, out, {"Name": "World"})

    def test_preview_raises_for_missing_template(self):
        engine = OdtPlaceholderEngine()
        with self.assertRaises(FileNotFoundError):
            engine.preview("missing-template.odt", {"Name": "World"})

    def test_preview_passes_filled_odt_in_memory(self):
        module = "endohelper.engines.template_odt_placeholders"
        with tempfile.TemporaryDirectory() as tmp:
            template = os.path.join(tmp, "template.odt")
            _make_minimal_odt(template, "Hello {{Name}}!")
            with open(template, "rb") as source:
                template_bytes = source.read()

            engine = OdtPlaceholderEngine()
            with mock.patch("tempfile.tempdir", tmp), mock.patch(
                f"{module}._open_in_writer", return_value=True
            ) as opener:
                engine.preview(template, {"Name": "World"})

            opener.assert_called_once_with(mock.ANY, print_dialog=False)
            data = opener.call_args.args[0]
            self.assertIsInstance(data, bytes)
            with zipfile.ZipFile(io.BytesIO(data), "r") as document:
                self.assertEqual(document.read("content.xml").decode("utf-8"), "Hello World!")
            with open(template, "rb") as source:
                self.assertEqual(source.read(), template_bytes)
            self.assertEqual(os.listdir(tmp), [os.path.basename(template)])

    def test_preview_leaves_no_files_when_open_fails(self):
        module = "endohelper.engines.template_odt_placeholders"
        with tempfile.TemporaryDirectory() as tmp:
            template = os.path.join(tmp, "template.odt")
            _make_minimal_odt(template, "Hello {{Name}}!")
            with open(template, "rb") as source:
                template_bytes = source.read()

            engine = OdtPlaceholderEngine()
            with mock.patch("tempfile.tempdir", tmp), mock.patch(
                f"{module}._open_in_writer", side_effect=RuntimeError("writer failed")
            ) as opener:
                with self.assertRaisesRegex(RuntimeError, "writer failed"):
                    engine.preview(template, {"Name": "World"})

            self.assertEqual(opener.call_count, 1)
            with open(template, "rb") as source:
                self.assertEqual(source.read(), template_bytes)
            self.assertEqual(os.listdir(tmp), [os.path.basename(template)])

    def test_print_dialog_raises_for_missing_file(self):
        engine = OdtPlaceholderEngine()
        with self.assertRaises(FileNotFoundError):
            engine.print_dialog("missing-file.odt")

    def test_print_dialog_opens_existing_file(self):
        with tempfile.NamedTemporaryFile(suffix=".odt", delete=False) as tmp:
            file_path = tmp.name
        try:
            engine = OdtPlaceholderEngine()
            with mock.patch(
                "endohelper.engines.template_odt_placeholders._open_file_and_try_print_shortcut",
                return_value=True,
            ) as shortcut_mock:
                with mock.patch("os.startfile", create=True) as startfile_mock:
                    engine.print_dialog(file_path)

            self.assertEqual(shortcut_mock.call_count, 1)
            self.assertEqual(shortcut_mock.call_args.args[0], os.path.abspath(file_path))
            startfile_mock.assert_not_called()
        finally:
            try:
                os.remove(file_path)
            except OSError:
                pass

    def test_print_dialog_falls_back_to_print_verb_when_open_fails(self):
        with tempfile.NamedTemporaryFile(suffix=".odt", delete=False) as tmp:
            file_path = tmp.name
        try:
            engine = OdtPlaceholderEngine()
            with mock.patch(
                "endohelper.engines.template_odt_placeholders._open_file_and_try_print_shortcut",
                side_effect=OSError("open failed"),
            ):
                with mock.patch("os.startfile", create=True) as startfile_mock:
                    engine.print_dialog(file_path)

            startfile_mock.assert_called_once_with(os.path.abspath(file_path), "print")
        finally:
            try:
                os.remove(file_path)
            except OSError:
                pass

    def test_print_dialog_falls_back_to_open_when_print_verb_fails(self):
        with tempfile.NamedTemporaryFile(suffix=".odt", delete=False) as tmp:
            file_path = tmp.name
        try:
            engine = OdtPlaceholderEngine()
            with mock.patch(
                "endohelper.engines.template_odt_placeholders._open_file_and_try_print_shortcut",
                side_effect=OSError("open failed"),
            ):
                with mock.patch(
                    "os.startfile",
                    side_effect=[RuntimeError("no print verb"), None],
                    create=True,
                ) as startfile_mock:
                    engine.print_dialog(file_path)

            abs_path = os.path.abspath(file_path)
            self.assertEqual(startfile_mock.call_count, 2)
            self.assertEqual(startfile_mock.call_args_list[0].args, (abs_path, "print"))
            self.assertEqual(startfile_mock.call_args_list[1].args, (abs_path,))
        finally:
            try:
                os.remove(file_path)
            except OSError:
                pass

    def test_print_dialog_returns_when_file_opened_for_manual_print(self):
        with tempfile.NamedTemporaryFile(suffix=".odt", delete=False) as tmp:
            file_path = tmp.name
        try:
            engine = OdtPlaceholderEngine()
            with mock.patch(
                "endohelper.engines.template_odt_placeholders._open_file_and_try_print_shortcut",
                return_value=False,
            ):
                with mock.patch("os.startfile", create=True) as startfile_mock:
                    engine.print_dialog(file_path)

            startfile_mock.assert_not_called()
        finally:
            try:
                os.remove(file_path)
            except OSError:
                pass

    def test_print_dialog_raises_when_all_open_attempts_fail(self):
        with tempfile.NamedTemporaryFile(suffix=".odt", delete=False) as tmp:
            file_path = tmp.name
        try:
            engine = OdtPlaceholderEngine()
            with mock.patch(
                "endohelper.engines.template_odt_placeholders._open_file_and_try_print_shortcut",
                side_effect=OSError("open failed"),
            ):
                with mock.patch(
                    "os.startfile",
                    side_effect=[RuntimeError("no print verb"), RuntimeError("open failed again")],
                    create=True,
                ):
                    with self.assertRaisesRegex(RuntimeError, "no print verb"):
                        engine.print_dialog(file_path)
        finally:
            try:
                os.remove(file_path)
            except OSError:
                pass

    def test_template_print_passes_filled_odt_in_memory(self):
        module = "endohelper.engines.template_odt_placeholders"
        with tempfile.TemporaryDirectory() as tmp:
            template = os.path.join(tmp, "consent.odt")
            _make_minimal_odt(template, "Согласие: {{PatientName}}")
            with open(template, "rb") as source:
                template_bytes = source.read()

            with mock.patch("tempfile.tempdir", tmp), mock.patch(
                f"{module}._open_in_writer", return_value=True
            ) as opener:
                self.assertTrue(
                    print_template_with_dialog(template, {"PatientName": "Учебная запись"})
                )

            opener.assert_called_once_with(mock.ANY, print_dialog=True)
            data = opener.call_args.args[0]
            self.assertIsInstance(data, bytes)
            with zipfile.ZipFile(io.BytesIO(data), "r") as document:
                content = document.read("content.xml").decode("utf-8")
            self.assertIn("Учебная запись", content)
            with open(template, "rb") as source:
                self.assertEqual(source.read(), template_bytes)
            self.assertEqual(os.listdir(tmp), [os.path.basename(template)])

    def test_template_print_leaves_no_files_when_open_fails(self):
        module = "endohelper.engines.template_odt_placeholders"
        with tempfile.TemporaryDirectory() as tmp:
            template = os.path.join(tmp, "consent.odt")
            _make_minimal_odt(template, "Согласие: {{PatientName}}")
            with open(template, "rb") as source:
                template_bytes = source.read()

            with mock.patch("tempfile.tempdir", tmp), mock.patch(
                f"{module}._open_in_writer", side_effect=RuntimeError("writer failed")
            ) as opener:
                with self.assertRaisesRegex(RuntimeError, "writer failed"):
                    print_template_with_dialog(template, {"PatientName": "Учебная запись"})

            self.assertEqual(opener.call_count, 1)
            with open(template, "rb") as source:
                self.assertEqual(source.read(), template_bytes)
            self.assertEqual(os.listdir(tmp), [os.path.basename(template)])


if __name__ == "__main__":
    unittest.main()

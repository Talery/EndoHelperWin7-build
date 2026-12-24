import logging
import os
import tempfile
import threading
import unittest
from unittest import mock

from endohelper.core.errors import ExternalDependencyError
import endohelper.engines.word_com_preview_helpers as PREVIEW_HELPERS


def _try_import_word_helpers():
    try:
        import endohelper.engines.template_word_com_placeholders as mod
        return mod
    except Exception:
        return None


WORD_MOD = _try_import_word_helpers()
WORD_COM_ERROR = RuntimeError
if WORD_MOD is not None:
    errors = WORD_MOD.WORD_COM_OPERATION_ERRORS
    WORD_COM_ERROR = errors[0] if isinstance(errors, tuple) else errors


class _FakeDoc:
    def __init__(self, full_name, on_close=None):
        self.FullName = full_name
        self.Name = os.path.basename(full_name)
        self._on_close = on_close
        self.close_calls = 0
        self.activate_calls = 0

    def Activate(self):
        self.activate_calls += 1

    def Close(self, SaveChanges=False):
        _ = SaveChanges
        self.close_calls += 1
        if callable(self._on_close):
            self._on_close(self)


class _FakeDocuments:
    def __init__(self):
        self._docs = []
        self.opened_paths = []

    @property
    def Count(self):
        return len(self._docs)

    def __call__(self, index):
        return self._docs[int(index) - 1]

    def _remove_doc(self, doc):
        try:
            self._docs.remove(doc)
        except ValueError:
            pass

    def Open(self, file_path, ReadOnly=True, AddToRecentFiles=False):
        _ = ReadOnly, AddToRecentFiles
        self.opened_paths.append(file_path)
        doc = _FakeDoc(file_path, on_close=self._remove_doc)
        self._docs.append(doc)
        return doc


class _FakeDialog:
    def __init__(self, side_effect=None):
        self._side_effect = side_effect
        self.show_calls = 0

    def Show(self):
        self.show_calls += 1
        if self._side_effect is not None:
            raise self._side_effect
        return True


class _FakeWordBasic:
    def __init__(self, side_effect=None):
        self._side_effect = side_effect
        self.calls = 0

    def FilePrint(self):
        self.calls += 1
        if self._side_effect is not None:
            raise self._side_effect
        return True


class _FakeWordApp:
    def __init__(self, dialog_side_effect=None, wordbasic_side_effect=None):
        self.Visible = False
        self.DisplayAlerts = 7
        self.Documents = _FakeDocuments()
        self.WordBasic = _FakeWordBasic(wordbasic_side_effect)
        self._dialog = _FakeDialog(dialog_side_effect)
        self.dialog_ids = []
        self.activate_calls = 0

    def Dialogs(self, dialog_id):
        self.dialog_ids.append(int(dialog_id))
        return self._dialog

    def Activate(self):
        self.activate_calls += 1


class _FakeRange:
    def __init__(self, text):
        self.Text = text


class _FakeTextFrame:
    def __init__(self, text):
        self.HasText = True
        self.TextRange = _FakeRange(text)


class _FakeShape:
    def __init__(self, text):
        self.TextFrame = _FakeTextFrame(text)


class _FakeHeaderFooter:
    def __init__(self, text, shape_texts=None):
        self.Range = _FakeRange(text)
        self.Shapes = [_FakeShape(v) for v in (shape_texts or [])]


class _FakeSectionForReplace:
    def __init__(self, headers=None, footers=None):
        self._headers = headers or {}
        self._footers = footers or {}

    def Headers(self, idx):
        return self._headers[idx]

    def Footers(self, idx):
        return self._footers[idx]


class _FakeDocForReplace:
    def __init__(self, content_text, sections, shape_texts=None):
        self.Content = _FakeRange(content_text)
        self.Sections = sections
        self.Shapes = [_FakeShape(v) for v in (shape_texts or [])]


class _FakeWordUiState:
    def __init__(self):
        self.Visible = True
        self.DisplayAlerts = 7
        self.ScreenUpdating = True


class _FaultyWordUiState:
    def __getattribute__(self, name):
        if name in {"Visible", "DisplayAlerts", "ScreenUpdating"}:
            raise WORD_COM_ERROR("blocked get")
        return object.__getattribute__(self, name)

    def __setattr__(self, name, value):
        if name in {"Visible", "DisplayAlerts", "ScreenUpdating"}:
            raise WORD_COM_ERROR("blocked set")
        object.__setattr__(self, name, value)


class _FakeQuitWordApp:
    def __init__(self, wait_until=None):
        self.wait_until = wait_until
        self.quit_calls = []

    def Quit(self, SaveChanges):
        self.quit_calls.append((threading.get_ident(), SaveChanges))
        if self.wait_until is not None:
            self.wait_until.wait(timeout=1)


class _ImmediateThread:
    def __init__(self, *args, **kwargs):
        self._target = kwargs.get("target")
        self._kwargs = dict(kwargs.get("kwargs") or {})
        self.name = kwargs.get("name")
        self.daemon = kwargs.get("daemon")
        self.started = False

    def start(self):
        self.started = True
        if callable(self._target):
            self._target(**self._kwargs)


class TestPreviewCleanupHelpers(unittest.TestCase):
    def setUp(self):
        PREVIEW_HELPERS._CLEANUP_STATE["running"] = False
        PREVIEW_HELPERS._CLEANUP_STATE["last_started"] = 0.0

    def tearDown(self):
        PREVIEW_HELPERS._CLEANUP_STATE["running"] = False
        PREVIEW_HELPERS._CLEANUP_STATE["last_started"] = 0.0

    def test_schedule_stale_preview_dirs_cleanup_starts_daemon_thread(self):
        logger = mock.Mock()
        created_threads = []

        def _thread_factory(*args, **kwargs):
            thread = _ImmediateThread(*args, **kwargs)
            created_threads.append(thread)
            return thread

        with mock.patch.object(
            PREVIEW_HELPERS,
            "_cleanup_stale_preview_dirs",
        ) as cleanup, mock.patch.object(
            PREVIEW_HELPERS.threading,
            "Thread",
            side_effect=_thread_factory,
        ):
            scheduled = PREVIEW_HELPERS._schedule_stale_preview_dirs_cleanup(
                "endohelper_preview_",
                set(),
                logger=logger,
                min_interval_seconds=0,
            )

        self.assertTrue(scheduled)
        self.assertEqual(len(created_threads), 1)
        self.assertTrue(created_threads[0].started)
        self.assertEqual(created_threads[0].name, "EndoHelperPreviewCleanup")
        self.assertTrue(created_threads[0].daemon)
        cleanup.assert_called_once_with("endohelper_preview_", set(), max_age_seconds=7 * 24 * 60 * 60)
        self.assertFalse(PREVIEW_HELPERS._CLEANUP_STATE["running"])

    def test_schedule_stale_preview_dirs_cleanup_skips_when_running(self):
        PREVIEW_HELPERS._CLEANUP_STATE["running"] = True
        logger = mock.Mock()

        with mock.patch.object(PREVIEW_HELPERS.threading, "Thread") as thread_mock:
            scheduled = PREVIEW_HELPERS._schedule_stale_preview_dirs_cleanup(
                "endohelper_preview_",
                set(),
                logger=logger,
                min_interval_seconds=0,
            )

        self.assertFalse(scheduled)
        thread_mock.assert_not_called()


class TestWordComHelpers(unittest.TestCase):
    @unittest.skipIf(WORD_MOD is None, "Word helpers unavailable")
    def test_fill_aborts_on_failed_or_incomplete_replacement(self):
        word = mock.Mock()
        word.Documents.Count = 0
        doc = word.Documents.Open.return_value
        doc.Content.Text = "{{PatientName}}"
        for error in (RuntimeError("Word error"), None):
            doc.Content.Duplicate.Find.Execute.side_effect = error
            with mock.patch.object(WORD_MOD, "_get_word_app", return_value=word), mock.patch.object(
                WORD_MOD, "_save_document"
            ) as save, mock.patch.object(WORD_MOD, "_remember_word_process"):
                with self.assertRaises(RuntimeError if error else ValueError):
                    WORD_MOD.WordComPlaceholderEngine()._fill_once("template.docx", "out.docx", {"PatientName": "A"})
                save.assert_not_called()
                doc.Close.assert_called_with(SaveChanges=False)

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_word_file_format_from_ext(self):
        self.assertEqual(WORD_MOD._word_file_format_from_ext("a.docx"), 16)
        self.assertEqual(WORD_MOD._word_file_format_from_ext("a.docm"), 13)
        self.assertEqual(WORD_MOD._word_file_format_from_ext("a.dotx"), 14)
        self.assertEqual(WORD_MOD._word_file_format_from_ext("a.dotm"), 15)
        self.assertEqual(WORD_MOD._word_file_format_from_ext("a.unknown"), 16)

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_extract_placeholders_from_text(self):
        text = "Hello {{A}} and [[B]] and {{A}}."
        keys = WORD_MOD._extract_placeholders_from_text(text)
        self.assertEqual(keys, {"A", "B"})

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_split_replacement_pairs_separates_long_values(self):
        long_value = "X" * (WORD_MOD._WORD_REPLACE_MAX + 1)
        pairs, long_pairs = WORD_MOD._split_replacement_pairs(
            keys=["SHORT", "LONG"],
            fields={"SHORT": "ok", "LONG": long_value},
        )

        self.assertEqual(
            set(pairs),
            {("{{SHORT}}", "ok"), ("[[SHORT]]", "ok")},
        )
        self.assertEqual(
            set(long_pairs),
            {("{{LONG}}", long_value), ("[[LONG]]", long_value)},
        )

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_replace_placeholders_everywhere_visits_main_ranges(self):
        section = _FakeSectionForReplace(
            headers={
                1: _FakeHeaderFooter("header {{B}}", shape_texts=["shape header {{C}}"]),
                2: _FakeHeaderFooter("header 2 no placeholders"),
                3: _FakeHeaderFooter("header 3 no placeholders"),
            },
            footers={
                1: _FakeHeaderFooter("footer [[B]]"),
                2: _FakeHeaderFooter("footer 2 no placeholders"),
                3: _FakeHeaderFooter("footer 3 no placeholders"),
            },
        )
        doc = _FakeDocForReplace(
            content_text="content {{A}}",
            sections=[section],
            shape_texts=["shape doc [[A]]", "shape doc no placeholders"],
        )

        calls = []

        def _capture_replace(rng, keys, fields):
            calls.append((rng.Text, set(keys), dict(fields)))

        with mock.patch.object(WORD_MOD, "_replace_placeholders_in_range", side_effect=_capture_replace):
            WORD_MOD._replace_placeholders_everywhere(doc, {"A": "va", "B": "vb", "C": "vc"})

        seen = {(text, tuple(sorted(keys))) for text, keys, _ in calls}
        self.assertEqual(
            seen,
            {
                ("content {{A}}", ("A",)),
                ("header {{B}}", ("B",)),
                ("footer [[B]]", ("B",)),
                ("shape doc [[A]]", ("A",)),
                ("shape header {{C}}", ("C",)),
            },
        )

        for _, _, fields in calls:
            self.assertEqual(fields, {"A": "va", "B": "vb", "C": "vc"})

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_iter_all_replace_ranges_includes_content_headers_footers_and_shapes(self):
        section = _FakeSectionForReplace(
            headers={
                1: _FakeHeaderFooter("header {{B}}", shape_texts=["shape header {{C}}"]),
                2: _FakeHeaderFooter("header 2 no placeholders"),
                3: _FakeHeaderFooter("header 3 no placeholders"),
            },
            footers={
                1: _FakeHeaderFooter("footer [[B]]"),
                2: _FakeHeaderFooter("footer 2 no placeholders"),
                3: _FakeHeaderFooter("footer 3 no placeholders"),
            },
        )
        doc = _FakeDocForReplace(
            content_text="content {{A}}",
            sections=[section],
            shape_texts=["shape doc [[A]]"],
        )

        texts = [rng.Text for rng in WORD_MOD._iter_all_replace_ranges(doc)]
        self.assertIn("content {{A}}", texts)
        self.assertIn("header {{B}}", texts)
        self.assertIn("footer [[B]]", texts)
        self.assertIn("shape doc [[A]]", texts)
        self.assertIn("shape header {{C}}", texts)

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_replace_placeholders_in_doc_range_filters_missing_keys(self):
        fields = {"A": "va", "B": "vb"}
        field_keys = set(fields.keys())
        called = []

        def _capture_replace(rng, keys, payload):
            called.append((rng.Text, set(keys), dict(payload)))

        with mock.patch.object(WORD_MOD, "_replace_placeholders_in_range", side_effect=_capture_replace):
            WORD_MOD._replace_placeholders_in_doc_range(_FakeRange("{{MISSING}}"), fields, field_keys)
            WORD_MOD._replace_placeholders_in_doc_range(_FakeRange("{{A}} [[B]]"), fields, field_keys)

        self.assertEqual(len(called), 1)
        text, keys, payload = called[0]
        self.assertEqual(text, "{{A}} [[B]]")
        self.assertEqual(keys, {"A", "B"})
        self.assertEqual(payload, fields)

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_prepare_fill_paths_raises_when_template_missing(self):
        missing = os.path.join(tempfile.gettempdir(), "endohelper_missing_template.docx")
        if os.path.exists(missing):
            os.remove(missing)

        with self.assertRaises(FileNotFoundError):
            WORD_MOD._prepare_fill_paths(missing, "out.docx")

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_prepare_fill_paths_creates_output_dir_and_shortens_paths(self):
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tmp:
            template_path = tmp.name
        self.addCleanup(lambda: os.path.exists(template_path) and os.remove(template_path))

        out_path = os.path.join(tempfile.gettempdir(), "endohelper_test_out", "result.docx")
        template_abs = os.path.abspath(template_path)
        out_abs = os.path.abspath(out_path)
        out_dir = os.path.dirname(out_abs)

        with mock.patch.object(WORD_MOD, "_maybe_short_path", return_value="SHORT_TEMPLATE") as short_tpl, mock.patch.object(
            WORD_MOD,
            "_shorten_out_path",
            return_value="SHORT_OUT",
        ) as short_out, mock.patch.object(WORD_MOD.os, "makedirs") as makedirs:
            got_template, got_out = WORD_MOD._prepare_fill_paths(template_path, out_path)

        makedirs.assert_called_once_with(out_dir, exist_ok=True)
        short_tpl.assert_called_once_with(template_abs)
        short_out.assert_called_once_with(out_abs)
        self.assertEqual((got_template, got_out), ("SHORT_TEMPLATE", "SHORT_OUT"))

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_normalize_preview_extension(self):
        self.assertEqual(WORD_MOD._normalize_preview_extension("a.dotx"), ".docx")
        self.assertEqual(WORD_MOD._normalize_preview_extension("a.dotm"), ".docx")
        self.assertEqual(WORD_MOD._normalize_preview_extension("a.docx"), ".docx")
        self.assertEqual(WORD_MOD._normalize_preview_extension("a.docm"), ".docm")
        self.assertEqual(WORD_MOD._normalize_preview_extension("a.doc"), ".doc")
        self.assertEqual(WORD_MOD._normalize_preview_extension("a.rtf"), ".docx")

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_prepare_preview_output_path_uses_short_temp_dir(self):
        raw_dir = os.path.join("Temp", "endohelper_preview_abc")
        short_dir = r"C:\Temp\ENDOHE~1"
        expected = os.path.join(short_dir, "preview.abc.docm")

        with mock.patch.object(WORD_MOD, "_cleanup_stale_preview_dirs") as cleanup, mock.patch.object(
            WORD_MOD.tempfile,
            "mkdtemp",
            return_value=raw_dir,
        ) as mkdtemp, mock.patch.object(WORD_MOD, "_register_preview_dir") as register, mock.patch.object(
            WORD_MOD,
            "_maybe_short_path",
            return_value=short_dir,
        ):
            out = WORD_MOD._prepare_preview_output_path(".docm")

        cleanup.assert_not_called()
        mkdtemp.assert_called_once_with(prefix=WORD_MOD._PREVIEW_DIR_PREFIX)
        register.assert_called_once_with(raw_dir)
        self.assertEqual(out, expected)

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_preview_isolated_read_only_copies_without_word_save(self):
        engine = WORD_MOD.WordComPlaceholderEngine()
        word = _FakeWordApp()
        with tempfile.TemporaryDirectory() as root, mock.patch.object(
            WORD_MOD, "_get_word_app", return_value=word,
        ), mock.patch.object(WORD_MOD, "_replace_placeholders_everywhere") as replace, mock.patch.object(
            WORD_MOD, "_save_document",
        ) as save, mock.patch.object(word.Documents, "Open", wraps=word.Documents.Open) as opened:
            for ext in (".docx", ".docm", ".doc"):
                source = os.path.join(root, "source" + ext)
                with open(source, "wb") as stream:
                    stream.write(b"template")
                for value in ("one", "two"):
                    engine.preview(source, {"A": value})
                    path = word.Documents.opened_paths[-1]
                    self.addCleanup(WORD_MOD._cleanup_preview_dir, os.path.dirname(os.path.realpath(path)))
                    opened.assert_called_with(path, ReadOnly=True, AddToRecentFiles=False)
                    self.assertNotEqual(os.path.realpath(path), os.path.realpath(source))
                    self.assertTrue(path.endswith(ext))
                    with open(path, "rb") as stream:
                        self.assertEqual(stream.read(), b"template")
                    doc = word.Documents(word.Documents.Count)
                    replace.assert_called_with(doc, {"A": value})
                    self.assertTrue(doc.Saved)
                    self.assertEqual(doc.close_calls, 0)
                    self.assertEqual(doc.activate_calls, 1)
                with open(source, "rb") as stream:
                    self.assertEqual(stream.read(), b"template")
            self.assertEqual(len({os.path.basename(p) for p in word.Documents.opened_paths}), 6)
            self.assertTrue(word.Visible)
            save.assert_not_called()

    def test_preview_timings_reach_diagnostic_log_without_fields(self):
        from endohelper.ui.app_utils_logging import _DiagnosticFormatter

        engine = WORD_MOD.WordComPlaceholderEngine()
        word = _FakeWordApp()
        with tempfile.TemporaryDirectory() as root, mock.patch.object(
            WORD_MOD, "_get_word_app", return_value=word,
        ), mock.patch.object(WORD_MOD, "_replace_placeholders_everywhere"):
            source = os.path.join(root, "secret.docx")
            open(source, "wb").close()
            with self.assertLogs(WORD_MOD._LOGGER, level=logging.INFO) as logs:
                engine.preview(source, {"A": "private-value"})
            self.addCleanup(WORD_MOD._cleanup_preview_dir, os.path.dirname(os.path.realpath(word.Documents.opened_paths[0])))
            output = " ".join(_DiagnosticFormatter().format(record) for record in logs.records)
            for phase in ("copy", "connect", "load", "fill", "show"):
                self.assertIn(phase + "_ms=", output)
            self.assertNotIn("secret", output)
            self.assertNotIn("private-value", output)

    def test_dot_preview_in_memory_respects_manual_edits(self):
        engine = WORD_MOD.WordComPlaceholderEngine()
        word = _FakeWordApp()
        doc = _FakeDoc("Document1")
        doc.Path = ""
        word.Documents.Add = mock.Mock(return_value=doc)
        state = {"app": word}
        with tempfile.TemporaryDirectory() as root, mock.patch.object(
            WORD_MOD, "_get_word_app", return_value=word,
        ), mock.patch.object(WORD_MOD._THREAD_STATE, "state", state, create=True), mock.patch.object(
            WORD_MOD, "_replace_placeholders_everywhere",
        ) as replace, mock.patch.object(
            WORD_MOD, "_save_document",
        ) as save:
            source = os.path.join(root, "source.dotm")
            open(source, "wb").close()
            # Короткое имя Windows обрезает DOTM до DOT.
            with mock.patch.object(
                WORD_MOD, "_maybe_short_path", side_effect=lambda p: "SOURCE~1.DOT" if p == source else p
            ):
                engine.preview(source, {"A": "1"})
            copy = word.Documents.Add.call_args.kwargs["Template"]
            self.addCleanup(WORD_MOD._cleanup_preview_dir, os.path.dirname(os.path.realpath(copy)))
            self.assertTrue(copy.endswith(".dotm"))
            self.assertTrue(os.path.isfile(copy))
            self.assertNotEqual(os.path.realpath(copy), os.path.realpath(source))
            word.Documents.Add.assert_called_once_with(Template=copy, NewTemplate=False)
            replace.assert_called_once_with(doc, {"A": "1"})
            save.assert_not_called()
            self.assertTrue(word.Visible)
            self.assertEqual(doc.close_calls, 0)
            word.Documents._docs.append(doc)
            self.assertTrue(WORD_MOD._can_close_word(word))
            doc.Saved = False
            self.assertFalse(WORD_MOD._can_close_word(word))
            doc.Saved = True
            doc.Path = root
            self.assertFalse(WORD_MOD._can_close_word(word))

    def test_failed_preview_closes_only_new_document_and_restores_visibility(self):
        engine = WORD_MOD.WordComPlaceholderEngine()
        word = _FakeWordApp()
        doc = _FakeDoc("Document2")
        word.Documents.Add = mock.Mock(return_value=doc)
        with tempfile.TemporaryDirectory() as root, mock.patch.object(
            WORD_MOD, "_get_word_app", return_value=word,
        ), mock.patch.object(WORD_MOD, "_replace_placeholders_everywhere", side_effect=ValueError("incomplete")):
            source = os.path.join(root, "source.dotx")
            open(source, "wb").close()
            with self.assertRaisesRegex(ValueError, "incomplete"):
                engine.preview(source, {})
        self.assertFalse(word.Visible)
        self.assertEqual(doc.close_calls, 1)

    def test_fill_uses_a_fresh_readonly_copy_and_leaves_existing_document_open(self):
        engine = WORD_MOD.WordComPlaceholderEngine()
        word = _FakeWordApp()
        with tempfile.TemporaryDirectory() as root, mock.patch.object(
            WORD_MOD, "_get_word_app", return_value=word
        ), mock.patch.object(WORD_MOD, "_replace_placeholders_everywhere"), mock.patch.object(
            WORD_MOD, "_save_document"
        ) as save, mock.patch.object(word.Documents, "Open", wraps=word.Documents.Open) as opened:
            for ext in (".docx", ".docm", ".doc"):
                source = os.path.join(root, "original" + ext)
                lock = os.path.join(root, "~$iginal" + ext)
                for path in (source, lock):
                    with open(path, "wb") as stream:
                        stream.write(b"unchanged")
                existing = word.Documents.Open(source, ReadOnly=False)
                names = set()
                for _ in range(2):
                    engine.fill(source, os.path.join(root, "result.docx"), {})
                    copy = opened.call_args.args[0]
                    opened.assert_called_with(copy, ReadOnly=True, AddToRecentFiles=False)
                    self.assertNotEqual(os.path.realpath(copy), os.path.realpath(source))
                    self.assertTrue(copy.endswith(ext))
                    self.assertFalse(os.path.exists(copy))
                    names.add(os.path.basename(copy))
                    self.assertEqual(existing.close_calls, 0)
                self.assertEqual(len(names), 2)
                for path in (source, lock):
                    with open(path, "rb") as stream:
                        self.assertEqual(stream.read(), b"unchanged")
            self.assertEqual(save.call_count, 6)

    def test_reject_template_as_output_before_starting_word(self):
        with tempfile.TemporaryDirectory() as root, mock.patch.object(WORD_MOD, "_get_word_app") as word:
            source = os.path.join(root, "original.docx")
            open(source, "wb").close()
            with self.assertRaisesRegex(ValueError, "шаблон"):
                WORD_MOD.WordComPlaceholderEngine().fill(source, source, {})
            word.assert_not_called()

    def test_no_retry_with_save_as_after_save_error(self):
        doc = mock.Mock()
        doc.SaveAs2.side_effect = PermissionError("locked")
        with self.assertRaises(PermissionError):
            WORD_MOD._save_document(doc, "busy.docx", 16)
        doc.SaveAs.assert_not_called()
        legacy = mock.Mock(spec=["SaveAs"])
        WORD_MOD._save_document(legacy, "new.docx", 16)
        legacy.SaveAs.assert_called_once_with("new.docx", FileFormat=16, AddToRecentFiles=False)

    def test_no_changes_to_global_word_options(self):
        word = mock.Mock()
        word.Options.SaveNormalPrompt = True
        word.Options.CheckGrammarAsYouType = True
        word.Options.CheckSpellingAsYouType = True
        WORD_MOD._runtime._configure_word_app(word)
        self.assertTrue(word.Options.SaveNormalPrompt)
        self.assertTrue(word.Options.CheckGrammarAsYouType)
        self.assertTrue(word.Options.CheckSpellingAsYouType)

    @unittest.skipUnless(os.name == "nt", "Windows sharing modes")
    def test_windows_busy_destination_is_preserved(self):
        import win32file

        with tempfile.TemporaryDirectory() as root, mock.patch.object(WORD_MOD, "_get_word_app") as word:
            source = os.path.join(root, "template.docx")
            existing = os.path.join(root, "existing.docx")
            open(source, "wb").close()
            with open(existing, "wb") as stream:
                stream.write(b"previous")
            handle = win32file.CreateFile(
                existing, win32file.GENERIC_READ, win32file.FILE_SHARE_READ,
                None, win32file.OPEN_EXISTING, 0, None,
            )
            try:
                with self.assertRaisesRegex(PermissionError, "другое имя"):
                    WORD_MOD.WordComPlaceholderEngine().fill(source, existing, {})
                word.assert_not_called()
            finally:
                handle.Close()
            with open(existing, "rb") as stream:
                self.assertEqual(stream.read(), b"previous")

    def test_preview_and_print_do_not_reuse_copy_on_rpc_retry(self):
        for mode in ("preview", "print_template_dialog"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as root:
                source = os.path.join(root, "template.docx")
                open(source, "wb").close()
                word = _FakeWordApp()
                with mock.patch.object(WORD_MOD, "_get_word_app", return_value=word), mock.patch.object(
                    WORD_MOD, "_replace_placeholders_everywhere",
                    side_effect=[RuntimeError("RPC unavailable"), None]
                ), mock.patch.object(WORD_MOD, "shutdown_word_cache") as reset:
                    getattr(WORD_MOD.WordComPlaceholderEngine(), mode)(source, {})
                reset.assert_called_once()
                first, second = word.Documents.opened_paths
                self.addCleanup(WORD_MOD._cleanup_preview_dir, os.path.dirname(os.path.realpath(second)))
                self.assertNotEqual(os.path.basename(first), os.path.basename(second))
                self.assertFalse(os.path.exists(first))
                self.assertEqual(os.path.isfile(second), mode == "preview")
                self.assertEqual(word.dialog_ids, [] if mode == "preview" else [88])

    def test_all_commands_preserve_an_edited_preview(self):
        word = _FakeWordApp()
        engine = WORD_MOD.WordComPlaceholderEngine()
        with tempfile.TemporaryDirectory() as root, mock.patch.object(
            WORD_MOD, "_get_word_app", return_value=word
        ), mock.patch.object(WORD_MOD, "_replace_placeholders_everywhere"), mock.patch.object(
            WORD_MOD, "_save_document"
        ) as save:
            source = os.path.join(root, "template.docx")
            open(source, "wb").close()
            engine.preview(source, {})
            edited = word.Documents(1)
            edited.Saved = False
            self.addCleanup(WORD_MOD._cleanup_preview_dir, os.path.dirname(os.path.realpath(edited.FullName)))
            engine.print_template_dialog(source, {})
            engine.print_template_dialog(source, {})
            engine.fill(source, os.path.join(root, "output.docx"), {})
            self.assertEqual(word.dialog_ids, [88, 88])
            self.assertEqual(len({os.path.basename(p) for p in word.Documents.opened_paths}), 4)
            self.assertEqual(word.Documents.Count, 1)
            self.assertFalse(edited.Saved)
            self.assertEqual(edited.close_calls, 0)
            save.assert_called_once()

    def test_generation_still_saves(self):
        engine = WORD_MOD.WordComPlaceholderEngine()
        word = _FakeWordApp()
        with mock.patch.object(WORD_MOD, "_get_word_app", return_value=word), mock.patch.object(
            WORD_MOD, "_replace_placeholders_everywhere",
        ), mock.patch.object(WORD_MOD, "_save_document") as save:
            engine._fill_once("source.docx", "output.docx", {})
        save.assert_called_once_with(mock.ANY, "output.docx", 16)
        self.assertEqual(word.Documents.Count, 0)

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_word_ui_state_helpers_roundtrip(self):
        word = _FakeWordUiState()

        state = WORD_MOD._capture_word_ui_state(word)
        self.assertEqual(state.as_tuple(), (True, 7, True))

        WORD_MOD._apply_quiet_word_ui_state(word)
        self.assertEqual(word.Visible, False)
        self.assertEqual(word.DisplayAlerts, 0)
        self.assertEqual(word.ScreenUpdating, False)

        WORD_MOD._restore_word_ui_state(word, state)
        self.assertEqual(word.Visible, True)
        self.assertEqual(word.DisplayAlerts, 7)
        self.assertEqual(word.ScreenUpdating, True)

        WORD_MOD._apply_quiet_word_ui_state(word)
        WORD_MOD._restore_word_ui_state(word, *state.as_tuple())
        self.assertEqual(word.Visible, True)
        self.assertEqual(word.DisplayAlerts, 7)
        self.assertEqual(word.ScreenUpdating, True)

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_safe_word_get_and_set_swallow_com_errors(self):
        faulty = _FaultyWordUiState()

        self.assertIsNone(WORD_MOD._safe_word_get(faulty, "Visible"))
        self.assertFalse(WORD_MOD._safe_word_set(faulty, "Visible", False))

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_cleanup_after_print_closes_only_its_document(self):
        word = _FakeWordApp()
        existing = word.Documents.Open(r"C:\temp\existing.docx")
        docs_before = {existing.FullName}
        new_doc = word.Documents.Open(r"C:\temp\new.docx")
        unrelated = word.Documents.Open("notes.docx")
        word.DisplayAlerts = 99
        word.Visible = True

        WORD_MOD._cleanup_after_print_dialog(
            word=word,
            doc=new_doc,
            docs_before=docs_before,
            old_alerts=7,
            old_visible=None,
        )

        self.assertEqual(existing.close_calls, 0)
        self.assertEqual(new_doc.close_calls, 1)
        self.assertEqual(unrelated.close_calls, 0)
        self.assertFalse(WORD_MOD._can_close_word(word))
        self.assertEqual(word.DisplayAlerts, 7)
        self.assertEqual(word.Visible, False)

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_quit_word_app_runs_in_owning_thread_without_kill(self):
        app = _FakeQuitWordApp()
        owner = threading.get_ident()
        state = {}
        with mock.patch.object(WORD_MOD, "_terminate_word_process") as terminate:
            WORD_MOD._quit_word_app_with_timeout(
                app=app,
                tid=owner,
                state=state,
            )
        self.assertEqual(app.quit_calls, [(owner, 0)])
        terminate.assert_not_called()

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_quit_word_app_with_timeout_kills_on_hang(self):
        released = threading.Event()
        app = _FakeQuitWordApp(wait_until=released)
        owner = threading.get_ident()
        state = {}
        with mock.patch.object(WORD_MOD, "_terminate_word_process", side_effect=lambda _state: released.set()) as terminate:
            WORD_MOD._quit_word_app_with_timeout(
                app=app,
                tid=owner,
                state=state,
                timeout_seconds=0.01,
            )
        self.assertEqual(app.quit_calls, [(owner, 0)])
        terminate.assert_called_once_with(state)

    @unittest.skipIf(WORD_MOD is None, "module import failed")
    def test_new_word_session_initializes_com_again_after_shutdown(self):
        pythoncom = mock.Mock()
        first, second = _FakeQuitWordApp(), _FakeQuitWordApp()
        with mock.patch.object(WORD_MOD, "_import_pythoncom", return_value=pythoncom), mock.patch.object(
            WORD_MOD, "_create_word_app", side_effect=[first, second],
        ) as create, mock.patch.object(WORD_MOD, "_get_word_pid", return_value=None):
            try:
                self.assertIs(WORD_MOD._get_word_app(), first)
                self.assertIs(WORD_MOD._get_word_app(), first)
                WORD_MOD.shutdown_word_cache()
                self.assertIs(WORD_MOD._get_word_app(), second)
            finally:
                WORD_MOD.shutdown_word_cache()

        self.assertEqual(create.call_count, 2)
        self.assertEqual(pythoncom.CoInitialize.call_count, 2)
        self.assertEqual(pythoncom.CoUninitialize.call_count, 2)

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_run_print_dialog_once_populates_context(self):
        fake_word = _FakeWordApp()
        context = WORD_MOD._PrintDialogContext()

        with mock.patch.object(WORD_MOD, "_get_word_app", return_value=fake_word), mock.patch.object(
            WORD_MOD,
            "_show_print_dialog_with_fallback",
        ) as show_dialog:
            WORD_MOD._run_print_dialog_once(r"C:\temp\file.docx", context)

        show_dialog.assert_called_once_with(fake_word)
        self.assertIs(context.word, fake_word)
        self.assertIsNotNone(context.doc)
        self.assertEqual(context.docs_before, set())
        self.assertIn(r"C:\temp\file.docx", fake_word.Documents.opened_paths)

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_run_print_dialog_once_keeps_context_when_dialog_raises(self):
        fake_word = _FakeWordApp()
        context = WORD_MOD._PrintDialogContext()

        with mock.patch.object(WORD_MOD, "_get_word_app", return_value=fake_word), mock.patch.object(
            WORD_MOD,
            "_show_print_dialog_with_fallback",
            side_effect=RuntimeError("boom"),
        ):
            with self.assertRaisesRegex(RuntimeError, "boom"):
                WORD_MOD._run_print_dialog_once(r"C:\temp\file.docx", context)

        self.assertIs(context.word, fake_word)
        self.assertIsNotNone(context.doc)
        self.assertIn(r"C:\temp\file.docx", fake_word.Documents.opened_paths)

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_is_rpc_unavailable_handles_word_com_markers(self):
        self.assertTrue(WORD_MOD._is_rpc_unavailable(Exception("RPC server unavailable")))
        self.assertTrue(WORD_MOD._is_rpc_unavailable(Exception("-2147417848")))
        self.assertTrue(WORD_MOD._is_rpc_unavailable(Exception("Word.Application.Documents")))
        self.assertFalse(WORD_MOD._is_rpc_unavailable(Exception("some other error")))

    @unittest.skipIf(WORD_MOD is None, "module import failed")
    def test_lazy_pythoncom_import_failure_raises_external_dependency_error(self):
        import builtins

        real_import = builtins.__import__

        def _fake_import(name, *args, **kwargs):
            if name == "pythoncom":
                raise ImportError("missing pythoncom")
            return real_import(name, *args, **kwargs)

        with mock.patch("builtins.__import__", side_effect=_fake_import):
            with self.assertRaises(ExternalDependencyError):
                WORD_MOD._import_pythoncom()

    @unittest.skipIf(WORD_MOD is None, "module import failed")
    def test_lazy_win32com_import_failure_raises_external_dependency_error(self):
        import builtins

        real_import = builtins.__import__

        def _fake_import(name, *args, **kwargs):
            if str(name).startswith("win32com"):
                raise ImportError("missing win32com")
            return real_import(name, *args, **kwargs)

        with mock.patch("builtins.__import__", side_effect=_fake_import):
            with self.assertRaises(ExternalDependencyError):
                WORD_MOD._import_win32com_client()

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_print_dialog_falls_back_to_wordbasic_when_dialog_fails(self):
        engine = WORD_MOD.WordComPlaceholderEngine()
        fake_word = _FakeWordApp(dialog_side_effect=RuntimeError("dialog failed"))

        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tmp:
            path = tmp.name
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))

        with mock.patch.object(WORD_MOD, "_get_word_app", return_value=fake_word), mock.patch.object(
            WORD_MOD, "_run_with_word_rpc_retry", side_effect=lambda operation: operation()
        ):
            engine.print_dialog(path)

        self.assertEqual(fake_word.dialog_ids, [88])
        self.assertEqual(fake_word._dialog.show_calls, 1)
        self.assertEqual(fake_word.WordBasic.calls, 1)

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_print_dialog_uses_short_path_for_word_open(self):
        engine = WORD_MOD.WordComPlaceholderEngine()
        fake_word = _FakeWordApp()

        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tmp:
            path = tmp.name
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        short_path = r"C:\TEMP\SHORT~1\PRINT.DOCX"

        with mock.patch.object(WORD_MOD, "_maybe_short_path", return_value=short_path), mock.patch.object(
            WORD_MOD, "_get_word_app", return_value=fake_word
        ), mock.patch.object(WORD_MOD, "_run_with_word_rpc_retry", side_effect=lambda operation: operation()):
            engine.print_dialog(path)

        self.assertEqual(fake_word.Documents.opened_paths, [short_path])
        self.assertEqual(fake_word.WordBasic.calls, 0)

    @unittest.skipIf(WORD_MOD is None, "module import failed")
    def test_print_template_opens_private_copy_and_preserves_original_and_lock(self):
        engine = WORD_MOD.WordComPlaceholderEngine()
        fields = {"PatientName": "Учебная запись"}
        with tempfile.TemporaryDirectory() as root:
            for ext in (".doc", ".docx", ".docm", ".dotx", ".dotm"):
                with self.subTest(ext=ext):
                    word = _FakeWordApp()
                    template = os.path.join(root, "док" + ext)
                    lock = os.path.join(root, "~$док" + ext)
                    for path in (template, lock):
                        with open(path, "wb") as stream:
                            stream.write(b"unchanged")
                    word.Documents.Add = mock.Mock(return_value=_FakeDoc("Document1"))
                    with mock.patch.object(
                        WORD_MOD, "_get_word_app", return_value=word
                    ), mock.patch.object(
                        word.Documents, "Open", wraps=word.Documents.Open
                    ) as opened, mock.patch.object(
                        WORD_MOD, "_replace_placeholders_everywhere"
                    ) as fill, mock.patch.object(WORD_MOD, "_save_document") as save:
                        self.assertTrue(engine.print_template_dialog(template, fields))
                    if ext in (".dotx", ".dotm"):
                        opened.assert_not_called()
                        copy = word.Documents.Add.call_args.kwargs["Template"]
                        word.Documents.Add.assert_called_once_with(Template=copy, NewTemplate=False)
                    else:
                        copy = opened.call_args.args[0]
                        opened.assert_called_once_with(copy, ReadOnly=True, AddToRecentFiles=False)
                    self.assertTrue(copy.endswith(ext))
                    self.assertNotEqual(os.path.realpath(copy), os.path.realpath(template))
                    self.assertFalse(os.path.exists(copy))
                    self.assertEqual(word.dialog_ids, [88])
                    doc, used_fields = fill.call_args.args
                    self.assertEqual(used_fields, fields)
                    self.assertEqual(doc.close_calls, 1)
                    self.assertEqual(word.Documents.Count, 0)
                    self.assertFalse(word.Visible)
                    save.assert_not_called()
                    for path in (template, lock):
                        with open(path, "rb") as stream:
                            self.assertEqual(stream.read(), b"unchanged")

    def test_print_copy_failure_does_not_launch_word_or_use_original(self):
        with tempfile.TemporaryDirectory() as root, mock.patch.object(
            WORD_MOD, "_get_word_app"
        ) as word, mock.patch.object(
            WORD_MOD._word_paths, "copy_preview_source", side_effect=PermissionError("locked")
        ) as copy:
            source = os.path.join(root, "док.docx")
            open(source, "wb").close()
            with self.assertRaisesRegex(PermissionError, "чтени"):
                WORD_MOD.WordComPlaceholderEngine().print_template_dialog(source, {})
            word.assert_not_called()
            self.assertFalse(os.path.exists(os.path.dirname(copy.call_args.args[1])))

    @unittest.skipUnless(os.name == "nt", "Windows sharing modes")
    def test_print_real_windows_exclusive_lock(self):
        import win32file

        with tempfile.TemporaryDirectory() as root, mock.patch.object(WORD_MOD, "_get_word_app") as word:
            source = os.path.join(root, "locked.docx")
            open(source, "wb").close()
            handle = win32file.CreateFile(
                source, win32file.GENERIC_READ, 0, None, win32file.OPEN_EXISTING, 0, None
            )
            try:
                with self.assertRaisesRegex(PermissionError, "чтени"):
                    WORD_MOD.WordComPlaceholderEngine().print_template_dialog(source, {})
                word.assert_not_called()
            finally:
                handle.Close()

    def test_print_removes_copy_after_field_error(self):
        word = _FakeWordApp()
        with tempfile.TemporaryDirectory() as root, mock.patch.object(
            WORD_MOD, "_get_word_app", return_value=word
        ), mock.patch.object(WORD_MOD, "_replace_placeholders_everywhere", side_effect=ValueError("incomplete")):
            source = os.path.join(root, "док.docx")
            open(source, "wb").close()
            with self.assertRaisesRegex(ValueError, "incomplete"):
                WORD_MOD.WordComPlaceholderEngine().print_template_dialog(source, {})
            self.assertFalse(os.path.exists(word.Documents.opened_paths[0]))
            self.assertTrue(os.path.exists(source))
            self.assertEqual(word.Documents.Count, 0)
            self.assertEqual(word.dialog_ids, [])

    @unittest.skipIf(WORD_MOD is None, "win32com/pythoncom not available")
    def test_print_dialog_raises_original_error_when_fallback_fails(self):
        engine = WORD_MOD.WordComPlaceholderEngine()
        fake_word = _FakeWordApp(
            dialog_side_effect=RuntimeError("dialog failed"),
            wordbasic_side_effect=RuntimeError("wordbasic failed"),
        )

        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tmp:
            path = tmp.name
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))

        with mock.patch.object(WORD_MOD, "_get_word_app", return_value=fake_word), mock.patch.object(
            WORD_MOD, "_run_with_word_rpc_retry", side_effect=lambda operation: operation()
        ):
            with self.assertRaisesRegex(RuntimeError, "dialog failed"):
                engine.print_dialog(path)


if __name__ == "__main__":
    unittest.main()

import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from endohelper.core.services.generation_service import GenerationResult
from endohelper.ui.app_actions import AppActionsMixin, PreparedPayload


class _Var:
    def __init__(self, value=""):
        self._value = value

    def get(self):
        return self._value

    def set(self, value):
        self._value = value


class _LabelCapture:
    def __init__(self):
        self.config = {}

    def configure(self, **kwargs):
        self.config.update(kwargs)


class _FakeWorker:
    def __init__(self):
        self.job = None

    def submit(self, op_name, target, on_success, on_error):
        self.job = (op_name, target, on_success, on_error)
        return 123

    def run_success(self):
        _op_name, target, on_success, on_error = self.job
        try:
            result = target()
        except Exception as exc:
            on_error(exc)
            return
        on_success(result)


class _DummyActions(AppActionsMixin):
    def __init__(self):
        self.last_saved_file = None
        self.excel_path_var = _Var("")
        self.template_path_var = _Var("")
        self.consent_template_path_var = _Var("")
        self.study_no_var = _Var("")
        self.sheet_name_var = _Var("")
        self.use_active_sheet_var = _Var(False)
        self.ignore_empty_var = _Var(False)
        self.default_save_dir_var = _Var("")
        self.column_mapping = {}
        self.column_start_cells = {}
        self._errors = []
        self._infos = []
        self._oks = []
        self.focus_called = False

    def log_err(self, msg):
        self._errors.append(msg)

    def log_info(self, msg):
        self._infos.append(msg)

    def log_ok(self, msg):
        self._oks.append(msg)

    def focus_study_no(self):
        self.focus_called = True

    def collect_protocol_texts(self):
        return {
            "EsophagusText": "E",
            "StomachText": "S",
            "DuodenumText": "D",
            "ConclusionText": "C",
        }

    def _load_replacements_safe(self):
        return ({"A": "B"}, {"Doc": "Doctor"}, {"Nurse": "Sister"})


class _DummyOperationActions(_DummyActions):
    def __init__(self):
        super().__init__()
        self.operation_protocol_no_var = _Var("")
        self.operation_base_var = _Var("")
        self.operation_start_time_var = _Var("")
        self.operation_end_time_var = _Var("")
        self.operation_anesthesiologist_var = _Var("")
        self.operation_assistant_var = _Var("")
        self.operation_table_sources = []
        self.operation_default_table_source_id = ""

    def _get_active_profile_spec(self):
        return SimpleNamespace(mode_kind="operation")

    def get_selected_operation_base(self):
        return {
            "title": "База",
            "table_source_id": "",
            "service_code": "A 16.14.042.002",
            "operation_name": "Операция",
            "main_disease": "Диагноз",
            "operation_description": "Описание",
            "operation_course": "Ход операции",
            "medical_devices": "Изделия",
        }


class _DummyGenerateActions(_DummyActions):
    def __init__(self, payload: PreparedPayload, fill_ok: bool = True):
        super().__init__()
        self._payload = payload
        self._fill_ok = fill_ok
        self.fill_calls = []

    def _prepare_payload(self, for_preview: bool, **_kwargs):
        return self._payload if not for_preview else None

    def _fill_and_save(self, fields: dict, out_path: str, **_kwargs) -> bool:
        self.fill_calls.append((fields, out_path))
        return bool(self._fill_ok)


class _DummyPreviewActions(_DummyActions):
    def __init__(self, payload: PreparedPayload):
        super().__init__()
        self._payload = payload

    def _prepare_payload(self, for_preview: bool, **_kwargs):
        return self._payload if for_preview else None


class _DummyBackgroundActions(_DummyActions):
    def __init__(self):
        super().__init__()
        self.background_worker = _FakeWorker()
        self._busy_events = []

    def _set_busy_state(self, enabled: bool, op_name: str = "", op_id=None):
        self._busy_events.append((enabled, op_name, op_id))

    def _build_generation_snapshot(self, for_preview: bool, **_kwargs):
        return {
            "request": "REQ_PREVIEW" if for_preview else "REQ_GENERATE",
            "template_path": r"C:\tmp\tpl.docx",
            "study_no": "42",
        }

    def _format_saved_file_log(self, path: str) -> str:
        return path


class _DummyTracedBackgroundActions(_DummyBackgroundActions):
    def __init__(self, trace):
        super().__init__()
        self._trace = trace

    def _set_busy_state(self, enabled: bool, op_name: str = "", op_id=None):
        self._trace.append("busy_on" if enabled else "busy_off")
        super()._set_busy_state(enabled, op_name=op_name, op_id=op_id)


class _DummyBatchActions(_DummyActions):
    def __init__(self, output_dir: str, fail_for=None):
        super().__init__()
        self.default_save_dir_var = _Var(output_dir)
        self.fill_calls = []
        self.busy_events = []
        self._fail_for = set(fail_for or ())

    def _set_busy_state(self, enabled: bool, op_name: str = "", op_id=None):
        self.busy_events.append((enabled, op_name, op_id))

    def _prepare_payload(self, for_preview: bool):
        if for_preview:
            return None
        study_no = str(self.study_no_var.get() or "").strip()
        if study_no in self._fail_for:
            return None
        return PreparedPayload(fields={"ProtocolNum": study_no}, default_filename=f"protocol-{study_no}.docx")

    def _fill_and_save(self, fields: dict, out_path: str) -> bool:
        self.fill_calls.append((dict(fields), out_path))
        with open(out_path, "wb") as f:
            f.write(b"x")
        return True


class _DummyActionsWithRealReplacements(AppActionsMixin):
    def __init__(self):
        self._errors = []
        self._infos = []
        self._oks = []
        self.replacements_path = ""

    def log_err(self, msg):
        self._errors.append(msg)

    def log_info(self, msg):
        self._infos.append(msg)

    def log_ok(self, msg):
        self._oks.append(msg)

    def _get_replacements_path(self):
        return self.replacements_path


class TestUiActionsServiceBoundary(unittest.TestCase):
    def test_controller_cancels_previous_timer_and_blocks_reentry(self):
        from endohelper.ui.actions_controller import ActionsController

        app = SimpleNamespace(after=mock.Mock(side_effect=["a", "b"]), after_cancel=mock.Mock())
        controller = ActionsController(app)
        controller.queue_study_lookup()
        controller.queue_study_lookup()
        app.after_cancel.assert_called_once_with("a")
        self.assertEqual(controller._study_lookup_job, "b")
        app._busy_op_name = "preview"
        controller.preview()
        controller.generate()

    def test_prepare_payload_calls_service_with_request(self):
        app = _DummyActions()
        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            template_path = os.path.join(tmp, "template.docx")
            with open(excel_path, "wb") as f:
                f.write(b"x")
            with open(template_path, "wb") as f:
                f.write(b"x")

            app.excel_path_var.set(excel_path)
            app.template_path_var.set(template_path)
            app.study_no_var.set("321")
            app.sheet_name_var.set("Лист1")
            app.use_active_sheet_var.set(True)
            app.ignore_empty_var.set(True)
            app.default_save_dir_var.set(tmp)
            app.column_mapping = {"study_no": "№ исследования"}
            app.column_start_cells = {"study_no": "A5"}

            service_result = GenerationResult(
                fields={"DoctorName": "D", "NurseName": "N", "DeviceNum": "X"},
                suggested_output_path=os.path.join(tmp, "x.docx"),
                default_filename="x.docx",
            )

            with mock.patch("endohelper.ui.app_actions.prepare_generation", return_value=service_result) as prep_mock:
                payload = app._prepare_payload(for_preview=False)

        self.assertIsNotNone(payload)
        self.assertEqual(payload.default_filename, "x.docx")
        self.assertEqual(payload.fields["DoctorName"], "D")
        prep_mock.assert_called_once()

        request = prep_mock.call_args.args[0]
        self.assertEqual(request.excel_path, excel_path)
        self.assertEqual(request.template_path, template_path)
        self.assertEqual(request.study_no, "321")
        self.assertEqual(request.sheet_name, "Лист1")
        self.assertTrue(request.use_active_sheet)
        self.assertTrue(request.ignore_empty)
        self.assertEqual(request.column_map["study_no"], "№ исследования")
        self.assertEqual(request.column_cells["study_no"], "A5")
        self.assertEqual(request.protocol_texts["ConclusionText"], "C")

    def test_prepare_payload_logs_service_error(self):
        app = _DummyActions()
        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            template_path = os.path.join(tmp, "template.docx")
            with open(excel_path, "wb") as f:
                f.write(b"x")
            with open(template_path, "wb") as f:
                f.write(b"x")

            app.excel_path_var.set(excel_path)
            app.template_path_var.set(template_path)
            app.study_no_var.set("11")
            app.default_save_dir_var.set(tmp)

            with mock.patch("endohelper.ui.app_actions.prepare_generation", side_effect=ValueError("boom")):
                payload = app._prepare_payload(for_preview=False)

        self.assertIsNone(payload)
        self.assertTrue(any("Ошибка подготовки полей: boom" in msg for msg in app._errors))

    def test_build_generation_snapshot_returns_request_context(self):
        app = _DummyActions()
        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            template_path = os.path.join(tmp, "template.docx")
            with open(excel_path, "wb") as f:
                f.write(b"x")
            with open(template_path, "wb") as f:
                f.write(b"x")

            app.excel_path_var.set(excel_path)
            app.template_path_var.set(template_path)
            app.study_no_var.set("321")
            app.default_save_dir_var.set(tmp)

            with mock.patch("endohelper.ui.app_actions.build_generation_request", return_value="REQ") as request_mock:
                snapshot = app._build_generation_snapshot(for_preview=False)

        self.assertEqual(
            snapshot,
            {
                "operation": None,
                "patient": "",
                "birth": "",
                "request": "REQ",
                "template_path": template_path,
                "study_no": "321",
            },
        )
        request_mock.assert_called_once()
        self.assertEqual(request_mock.call_args.kwargs["excel_path"], excel_path)
        self.assertEqual(request_mock.call_args.kwargs["template_path"], template_path)
        self.assertEqual(request_mock.call_args.kwargs["study_no"], "321")

    def test_generate_cancelled_in_save_dialog(self):
        payload = PreparedPayload(fields={"A": "1"}, default_filename="x.docx")
        app = _DummyGenerateActions(payload=payload, fill_ok=True)
        with mock.patch("endohelper.ui.app_actions.filedialog.asksaveasfilename", return_value=""):
            app.generate()

        self.assertEqual(app.fill_calls, [])
        self.assertIsNone(app.last_saved_file)
        self.assertTrue(any("Сохранение отменено." in msg for msg in app._infos))

    def test_generate_success_sets_last_saved_file(self):
        payload = PreparedPayload(fields={"A": "1"}, default_filename="x.docx")
        app = _DummyGenerateActions(payload=payload, fill_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "result.docx")
            with mock.patch("endohelper.ui.app_actions.filedialog.asksaveasfilename", return_value=out_path):
                app.generate()

        self.assertEqual(len(app.fill_calls), 1)
        self.assertEqual(app.fill_calls[0][0], {"A": "1"})
        self.assertEqual(app.last_saved_file, out_path)
        self.assertTrue(any("Готово! Файл сохранён" in msg for msg in app._oks))

    def test_generate_consent_uses_its_template_and_prints_without_saving(self):
        result = GenerationResult(
            fields={"PatientName": "Учебная запись"}, suggested_output_path="", default_filename="consent.docx"
        )
        with tempfile.TemporaryDirectory() as tmp:
            table = os.path.join(tmp, "patients.xlsx")
            template = os.path.join(tmp, "consent-template.docx")
            for path in (table, template):
                with open(path, "wb"):
                    pass

            for with_worker in (False, True):
                with self.subTest(with_worker=with_worker):
                    app = _DummyActions()
                    app.excel_path_var.set(table)
                    app.consent_template_path_var.set(template)
                    app.study_no_var.set("42")
                    app.last_saved_file = "earlier-protocol.docx"
                    if with_worker:
                        app.background_worker = _FakeWorker()

                    with mock.patch(
                        "endohelper.ui.app_actions.prepare_generation", return_value=result
                    ) as prepare, mock.patch(
                        "endohelper.ui.app_actions.print_template_with_dialog", return_value=True
                    ) as print_consent, mock.patch(
                        "endohelper.ui.app_actions.filedialog.asksaveasfilename"
                    ) as save_as, mock.patch("endohelper.ui.app_actions.fill_template_document") as fill:
                        app.generate_consent()
                        if with_worker:
                            print_consent.assert_not_called()
                            app.background_worker.run_success()

                    self.assertEqual(prepare.call_args.args[0].template_path, template)
                    print_consent.assert_called_once_with(template, result.fields)
                    save_as.assert_not_called()
                    fill.assert_not_called()
                    self.assertEqual(app.last_saved_file, "earlier-protocol.docx")
                    self.assertFalse(app._errors)

    def test_generate_aborts_when_fill_failed(self):
        payload = PreparedPayload(fields={"A": "1"}, default_filename="x.docx")
        app = _DummyGenerateActions(payload=payload, fill_ok=False)
        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "result.docx")
            with mock.patch("endohelper.ui.app_actions.filedialog.asksaveasfilename", return_value=out_path):
                app.generate()

        self.assertEqual(len(app.fill_calls), 1)
        self.assertIsNone(app.last_saved_file)
        self.assertEqual(app._oks, [])

    def test_generate_with_background_worker_submits_async_job(self):
        app = _DummyBackgroundActions()
        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "result.docx")
            result = GenerationResult(
                fields={"A": "1"},
                suggested_output_path=out_path,
                default_filename="result.docx",
            )
            with mock.patch("endohelper.ui.app_actions.filedialog.asksaveasfilename", return_value=out_path), mock.patch(
                "endohelper.ui.app_actions.prepare_generation",
                return_value=result,
            ), mock.patch("endohelper.ui.app_actions.fill_template_document") as fill_mock:
                app.generate()
                app.background_worker.run_success()

        self.assertEqual(app._busy_events[0], (True, "generate", 123))
        self.assertEqual(app._busy_events[-1], (False, "generate", 123))
        self.assertEqual(app.last_saved_file, out_path)
        fill_mock.assert_called_once_with(r"C:\tmp\tpl.docx", out_path, {"A": "1"})
        self.assertTrue(any("Готово! Файл сохранён" in msg for msg in app._oks))

    def test_generate_batch_logs_error_for_empty_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = _DummyBatchActions(output_dir=tmp)
            app.generate_batch(raw_study_numbers="")

        self.assertTrue(any("Batch-генерация: укажите список номеров" in msg for msg in app._errors))
        self.assertTrue(app.focus_called)

    def test_generate_batch_saves_files_and_restores_study_number(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = _DummyBatchActions(output_dir=tmp)
            app.study_no_var.set("101-103")
            app.generate_batch()

        self.assertEqual(len(app.fill_calls), 3)
        saved_names = [os.path.basename(path) for _fields, path in app.fill_calls]
        self.assertEqual(saved_names, ["protocol-101.docx", "protocol-102.docx", "protocol-103.docx"])
        self.assertEqual(app.study_no_var.get(), "101-103")
        self.assertEqual(app.busy_events[0], (True, "generate_batch", 0))
        self.assertEqual(app.busy_events[-1], (False, "generate_batch", 0))
        self.assertTrue(any("Batch-генерация завершена: успешно 3 из 3." in msg for msg in app._oks))

    def test_generate_batch_reports_partial_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = _DummyBatchActions(output_dir=tmp, fail_for={"102"})
            app.study_no_var.set("101-103")
            app.generate_batch()

        self.assertEqual(len(app.fill_calls), 2)
        self.assertTrue(any("успешно 2, ошибок 1, всего 3" in msg for msg in app._errors))

    def test_generate_batch_uses_parser_with_raw_input_and_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = _DummyBatchActions(output_dir=tmp)
            with mock.patch(
                "endohelper.ui.app_actions.parse_batch_study_numbers",
                return_value=["77"],
            ) as parse_mock:
                app.generate_batch(raw_study_numbers="77", max_items=10)

        parse_mock.assert_called_once_with("77", max_items=10)

    def test_preview_logs_import_error(self):
        payload = PreparedPayload(fields={"A": "1"}, default_filename="x.docx")
        app = _DummyPreviewActions(payload=payload)
        app.template_path_var.set(r"C:\tmp\tpl.docx")

        with mock.patch("endohelper.ui.app_actions.preview_template_document", side_effect=ImportError("no module")):
            app.preview()

        self.assertTrue(any("Не удалось импортировать preview_template_word" in msg for msg in app._errors))

    def test_preview_with_background_worker_submits_async_job(self):
        app = _DummyBackgroundActions()
        result = GenerationResult(
            fields={"A": "1"},
            suggested_output_path=r"C:\tmp\preview.docx",
            default_filename="preview.docx",
        )
        with mock.patch("endohelper.ui.app_actions.prepare_generation", return_value=result), mock.patch(
            "endohelper.ui.app_actions.preview_template_document"
        ) as preview_mock:
            app.preview()
            app.background_worker.run_success()

        self.assertEqual(app._busy_events[0], (True, "preview", 123))
        self.assertEqual(app._busy_events[-1], (False, "preview", 123))
        preview_mock.assert_called_once_with(r"C:\tmp\tpl.docx", {"A": "1"})
        self.assertTrue(any("Предпросмотр открыт." in msg for msg in app._oks))

    def test_preview_with_background_worker_opens_document_before_busy_state_is_cleared(self):
        trace = []
        app = _DummyTracedBackgroundActions(trace)
        result = GenerationResult(
            fields={"A": "1"},
            suggested_output_path=r"C:\tmp\preview.docx",
            default_filename="preview.docx",
        )

        def _preview(*_args, **_kwargs):
            trace.append("preview_open")

        with mock.patch("endohelper.ui.app_actions.prepare_generation", return_value=result), mock.patch(
            "endohelper.ui.app_actions.preview_template_document",
            side_effect=_preview,
        ):
            app.preview()
            app.background_worker.run_success()

        self.assertEqual(trace, ["busy_on", "preview_open", "busy_off"])

    def test_preview_with_background_worker_logs_import_error(self):
        app = _DummyBackgroundActions()
        result = GenerationResult(
            fields={"A": "1"},
            suggested_output_path=r"C:\tmp\preview.docx",
            default_filename="preview.docx",
        )
        with mock.patch("endohelper.ui.app_actions.prepare_generation", return_value=result), mock.patch(
            "endohelper.ui.app_actions.preview_template_document",
            side_effect=ImportError("no module"),
        ):
            app.preview()
            app.background_worker.run_success()

        self.assertEqual(app._busy_events[-1], (False, "preview", 123))
        self.assertTrue(any("preview_template_word" in msg for msg in app._errors))

    def test_print_last_uses_template_without_writing_a_copy(self):
        app = _DummyActions()
        app.template_path_var.set("template.docx")
        payload = PreparedPayload(fields={"A": "1"}, default_filename="x.docx")
        with mock.patch.object(app, "_prepare_payload", return_value=payload), mock.patch(
            "endohelper.ui.app_actions.print_template_with_dialog", return_value=True,
        ) as dialog, mock.patch("endohelper.ui.app_actions.tempfile.mkstemp") as create:
            app.print_last()
            dialog.side_effect = RuntimeError("print failed")
            app.print_last()
        create.assert_not_called()
        dialog.assert_called_with(app._normalize("template.docx"), payload.fields)
        self.assertEqual(len(app._oks), 1)
        self.assertIn("print failed", app._errors[-1])

    def test_operation_values_are_captured_before_worker_starts(self):
        app = _DummyOperationActions()
        app.operation_protocol_no_var.set("first")
        app.operation_start_time_var.set("10:00")
        app.operation_end_time_var.set("11:00")
        context = SimpleNamespace(study_no="777", request="request", template_path="tpl.docx")
        with mock.patch.object(app, "_build_generation_request_context", return_value=context):
            snapshot = app._build_generation_snapshot(for_preview=True)
        app.operation_protocol_no_var.set("second")
        result = SimpleNamespace(fields={"Date": "11.12.2026"}, default_filename="doc.docx")
        with mock.patch("endohelper.ui.app_actions.prepare_generation", return_value=result):
            self.assertEqual(app._prepare_snapshot_fields(snapshot)["OperationProtocolNum"], "first")

    def test_load_replacements_safe_uses_fingerprint_cache(self):
        app = _DummyActionsWithRealReplacements()
        fake_stat = SimpleNamespace(st_mtime_ns=1000, st_mtime=1.0, st_size=128)
        payload = ({"D": "1"}, {"Doc": "A"}, {"N": "B"})

        with mock.patch("endohelper.ui.app_actions.os.stat", return_value=fake_stat), mock.patch(
            "endohelper.config.replacements_store.load_replacements", return_value=payload
        ) as load_mock:
            r1 = app._load_replacements_safe()
            r2 = app._load_replacements_safe()

        self.assertEqual(r1, payload)
        self.assertEqual(r2, payload)
        load_mock.assert_called_once()

    def test_load_replacements_safe_reloads_when_fingerprint_changes(self):
        app = _DummyActionsWithRealReplacements()
        stat1 = SimpleNamespace(st_mtime_ns=1000, st_mtime=1.0, st_size=128)
        stat2 = SimpleNamespace(st_mtime_ns=2000, st_mtime=2.0, st_size=128)
        payload1 = ({"D": "1"}, {"Doc": "A"}, {"N": "B"})
        payload2 = ({"D": "2"}, {"Doc": "A"}, {"N": "B"})

        with mock.patch(
            "endohelper.ui.app_actions.os.stat",
            side_effect=[stat1, stat1, stat2, stat2],
        ), mock.patch(
            "endohelper.config.replacements_store.load_replacements",
            side_effect=[payload1, payload2],
        ) as load_mock:
            r1 = app._load_replacements_safe()
            r2 = app._load_replacements_safe()

        self.assertEqual(r1, payload1)
        self.assertEqual(r2, payload2)
        self.assertEqual(load_mock.call_count, 2)

    def test_load_replacements_safe_uses_profile_path_when_available(self):
        app = _DummyActionsWithRealReplacements()
        app.replacements_path = r"D:\profiles\replacements_colonoscopy.json"
        fake_stat = SimpleNamespace(st_mtime_ns=1000, st_mtime=1.0, st_size=128)
        payload = ({"D": "1"}, {"Doc": "A"}, {"N": "B"})
        expected = os.path.abspath(app.replacements_path)

        with mock.patch("endohelper.ui.app_actions.os.stat", return_value=fake_stat), mock.patch(
            "endohelper.config.replacements_store.load_replacements", return_value=payload
        ) as load_mock:
            app._load_replacements_safe()

        load_mock.assert_called_once_with(expected)

    def test_prepare_payload_expands_protocol_texts_for_profile(self):
        app = _DummyActions()
        app._expand_protocol_texts_for_profile = lambda texts: {
            **texts,
            "RectumText": texts.get("EsophagusText", ""),
        }
        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            template_path = os.path.join(tmp, "template.docx")
            with open(excel_path, "wb") as f:
                f.write(b"x")
            with open(template_path, "wb") as f:
                f.write(b"x")

            app.excel_path_var.set(excel_path)
            app.template_path_var.set(template_path)
            app.study_no_var.set("42")

            service_result = GenerationResult(
                fields={"DoctorName": "D"},
                suggested_output_path=os.path.join(tmp, "x.docx"),
                default_filename="x.docx",
            )
            with mock.patch("endohelper.ui.app_actions.prepare_generation", return_value=service_result) as prep_mock:
                payload = app._prepare_payload(for_preview=False)

        self.assertIsNotNone(payload)
        request = prep_mock.call_args.args[0]
        self.assertEqual(request.protocol_texts["EsophagusText"], "E")
        self.assertEqual(request.protocol_texts["RectumText"], "E")

    def test_prepare_payload_enriches_operation_fields(self):
        app = _DummyOperationActions()
        app.operation_protocol_no_var.set("64")
        app.operation_start_time_var.set("13:30")
        app.operation_end_time_var.set("14:30")
        app.operation_anesthesiologist_var.set("Малыйкин О.А.")
        app.operation_assistant_var.set("Петров П.П.")
        app.operation_base_var.set("База")

        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            template_path = os.path.join(tmp, "template.docx")
            with open(excel_path, "wb") as f:
                f.write(b"x")
            with open(template_path, "wb") as f:
                f.write(b"x")

            app.operation_table_sources = [{"id": "source_1", "excel_path": excel_path}]
            app.template_path_var.set(template_path)
            app.study_no_var.set("777")

            service_result = GenerationResult(
                fields={
                    "PatientName": "Петров А.И.",
                    "BirthDate": "18.03.1951",
                    "Date": "26.02.2026",
                    "ProtocolNum": "777",
                    "DoctorName": "Врач",
                    "NurseName": "М/с",
                },
                suggested_output_path=os.path.join(tmp, "x.docx"),
                default_filename="Петров А.И. №777.docx",
            )
            with mock.patch("endohelper.ui.app_actions.prepare_generation", return_value=service_result):
                payload = app._prepare_payload(for_preview=False)

        self.assertIsNotNone(payload)
        self.assertEqual(payload.fields["ProtocolNum"], "64")
        self.assertEqual(payload.fields["OperationProtocolNum"], "64")
        self.assertEqual(payload.fields["StudyNum"], "777")
        self.assertEqual(payload.fields["OperationDuration"], "01 час. 00 мин.")
        self.assertEqual(payload.fields["AnesthesiologistName"], "Малыйкин О.А.")
        self.assertEqual(payload.fields["AssistantName"], "Петров П.П.")
        self.assertEqual(payload.fields["OperationCourse"], "Ход операции")
        self.assertEqual(payload.fields["OperationMedicalDevices"], "Изделия")
        self.assertEqual(payload.default_filename, "Петров А.И. №64.docx")

    def test_prepare_payload_prefers_manual_operation_text_from_ui(self):
        app = _DummyOperationActions()
        app.operation_protocol_no_var.set("64")
        app.operation_start_time_var.set("13:30")
        app.operation_end_time_var.set("14:30")
        app.operation_anesthesiologist_var.set("Малыйкин О.А.")
        app.operation_base_var.set("База")
        app.protocol_get_conclusion_text = lambda: "Текст из формы должен подставиться"
        app.protocol_get_operation_course_text = lambda: "Ход из формы должен подставиться"

        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            template_path = os.path.join(tmp, "template.docx")
            with open(excel_path, "wb") as f:
                f.write(b"x")
            with open(template_path, "wb") as f:
                f.write(b"x")

            app.operation_table_sources = [{"id": "source_1", "excel_path": excel_path}]
            app.template_path_var.set(template_path)
            app.study_no_var.set("777")

            service_result = GenerationResult(
                fields={
                    "PatientName": "Петров А.И.",
                    "BirthDate": "18.03.1951",
                    "Date": "26.02.2026",
                    "ProtocolNum": "777",
                    "DoctorName": "Врач",
                    "NurseName": "М/с",
                },
                suggested_output_path=os.path.join(tmp, "x.docx"),
                default_filename="Петров А.И. №777.docx",
            )
            with mock.patch("endohelper.ui.app_actions.prepare_generation", return_value=service_result):
                payload = app._prepare_payload(for_preview=False)

        self.assertIsNotNone(payload)
        self.assertEqual(payload.fields["OperationDescription"], "Текст из формы должен подставиться")
        self.assertEqual(payload.fields["OperationCourse"], "Ход из формы должен подставиться")

    def test_prepare_payload_prefers_manual_operation_medical_devices_from_ui(self):
        app = _DummyOperationActions()
        app.operation_protocol_no_var.set("64")
        app.operation_start_time_var.set("13:30")
        app.operation_end_time_var.set("14:30")
        app.operation_anesthesiologist_var.set("Малыйкин О.А.")
        app.operation_base_var.set("База")
        app.protocol_get_operation_medical_devices_text = lambda: "Клипса, петля"

        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            template_path = os.path.join(tmp, "template.docx")
            with open(excel_path, "wb") as f:
                f.write(b"x")
            with open(template_path, "wb") as f:
                f.write(b"x")

            app.operation_table_sources = [{"id": "source_1", "excel_path": excel_path}]
            app.template_path_var.set(template_path)
            app.study_no_var.set("777")

            service_result = GenerationResult(
                fields={
                    "PatientName": "Петров А.И.",
                    "BirthDate": "18.03.1951",
                    "Date": "26.02.2026",
                    "ProtocolNum": "777",
                    "DoctorName": "Врач",
                    "NurseName": "М/с",
                },
                suggested_output_path=os.path.join(tmp, "x.docx"),
                default_filename="Петров А.И. №777.docx",
            )
            with mock.patch("endohelper.ui.app_actions.prepare_generation", return_value=service_result):
                payload = app._prepare_payload(for_preview=False)

        self.assertIsNotNone(payload)
        self.assertEqual(payload.fields["OperationMedicalDevices"], "Клипса, петля")

    def test_prepare_payload_rejects_zero_operation_duration(self):
        app = _DummyOperationActions()
        app.operation_protocol_no_var.set("64")
        app.operation_start_time_var.set("13:30")
        app.operation_end_time_var.set("13:30")
        app.operation_anesthesiologist_var.set("Малыйкин О.А.")
        app.operation_base_var.set("База")

        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            template_path = os.path.join(tmp, "template.docx")
            with open(excel_path, "wb") as f:
                f.write(b"x")
            with open(template_path, "wb") as f:
                f.write(b"x")

            app.operation_table_sources = [{"id": "source_1", "excel_path": excel_path}]
            app.template_path_var.set(template_path)
            app.study_no_var.set("777")

            service_result = GenerationResult(
                fields={
                    "PatientName": "Петров А.И.",
                    "BirthDate": "18.03.1951",
                    "Date": "26.02.2026",
                    "ProtocolNum": "777",
                    "DoctorName": "Врач",
                    "NurseName": "М/с",
                },
                suggested_output_path=os.path.join(tmp, "x.docx"),
                default_filename="Петров А.И. №777.docx",
            )
            with mock.patch("endohelper.ui.app_actions.prepare_generation", return_value=service_result):
                payload = app._prepare_payload(for_preview=False)

        self.assertIsNone(payload)
        self.assertTrue(any("0 минут" in msg for msg in app._errors))

    def test_suggest_default_filename_for_operation_uses_operation_protocol_no(self):
        app = _DummyOperationActions()
        app._study_lookup_last_fio = "Петров А.И."
        app.operation_protocol_no_var.set("64")

        value = app._suggest_default_filename("777", r"C:\tpl\template.docx")

        self.assertEqual(value, "Петров А.И. №64.docx")

    def test_queue_study_lookup_without_after_falls_back_to_direct_call(self):
        app = _DummyActions()
        app.refresh_study_lookup = mock.Mock()

        app.queue_study_lookup(delay_ms=120)

        app.refresh_study_lookup.assert_called_once_with()

    def test_refresh_study_lookup_updates_caption_from_service(self):
        app = _DummyActions()
        app.study_lookup_caption_var = _Var("")
        app.study_lookup_label = _LabelCapture()
        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            with open(excel_path, "wb") as f:
                f.write(b"x")
            app.excel_path_var.set(excel_path)
            app.study_no_var.set("77")

            study = SimpleNamespace(fio="Иванов И.И.")
            with mock.patch("endohelper.ui.app_actions_lookup.lookup_study_row", return_value=study) as lookup_mock, mock.patch(
                "endohelper.ui.app_actions_lookup.format_study_lookup_caption", return_value="Пациент: Иванов И.И."
            ):
                app.refresh_study_lookup(force=True)

        lookup_mock.assert_called_once()
        self.assertEqual(app.study_lookup_caption_var.get(), "Пациент: Иванов И.И.")
        self.assertEqual(app.study_lookup_label.config.get("style"), "PatientFound.TLabel")
        self.assertEqual(app._study_lookup_last_fio, "Иванов И.И.")

    def test_refresh_study_lookup_shows_not_found_caption(self):
        app = _DummyActions()
        app.study_lookup_caption_var = _Var("")
        app.study_lookup_label = _LabelCapture()
        app._study_lookup_last_fio = "Было"
        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            with open(excel_path, "wb") as f:
                f.write(b"x")
            app.excel_path_var.set(excel_path)
            app.study_no_var.set("999")

            with mock.patch("endohelper.ui.app_actions_lookup.lookup_study_row", side_effect=ValueError("missing")):
                app.refresh_study_lookup(force=True)

        self.assertIn("не найден", app.study_lookup_caption_var.get())
        self.assertEqual(app.study_lookup_label.config.get("style"), "PatientError.TLabel")
        self.assertEqual(app._study_lookup_last_fio, "")

    def test_background_lookup_ignores_stale_result_and_runs_only_latest_pending_request(self):
        app = _DummyActions()
        lookup_worker = _FakeWorker()
        app.services = SimpleNamespace(study_lookup_worker=lookup_worker)
        app.study_lookup_caption_var = _Var("")
        app.study_lookup_label = _LabelCapture()
        with tempfile.NamedTemporaryFile(suffix=".xlsx") as table, mock.patch(
            "endohelper.ui.app_actions_lookup.lookup_study_row",
            side_effect=lambda **request: SimpleNamespace(fio=f"Пациент {request['study_no']}"),
        ) as lookup, mock.patch(
            "endohelper.ui.app_actions_lookup.format_study_lookup_caption",
            side_effect=lambda study: study.fio,
        ):
            app.excel_path_var.set(table.name)
            app.study_no_var.set("10")
            app.refresh_study_lookup()
            first_job = lookup_worker.job
            lookup.assert_not_called()
            self.assertIn("поиск", app.study_lookup_caption_var.get())

            for number in ("11", "12"):
                app.study_no_var.set(number)
                app.refresh_study_lookup()
                self.assertIs(lookup_worker.job, first_job)

            lookup_worker.run_success()
            self.assertIn("поиск", app.study_lookup_caption_var.get())
            self.assertEqual(app._study_lookup_last_fio, "")
            lookup_worker.run_success()
            self.assertEqual(app.study_lookup_caption_var.get(), "Пациент 12")
            self.assertEqual(app._study_lookup_last_fio, "Пациент 12")
            self.assertEqual([call.kwargs["study_no"] for call in lookup.call_args_list], ["10", "12"])

    def test_save_dialog_name_never_waits_for_background_patient_lookup(self):
        app = _DummyActions()
        app.services = SimpleNamespace(study_lookup_worker=_FakeWorker())
        app._study_lookup_last_key = ("table.xlsx", "41")
        app._study_lookup_last_fio = "Предыдущий пациент"
        with mock.patch("endohelper.ui.app_actions.lookup_study_row") as lookup:
            value = app._suggest_default_filename("42", "template.docx")

        self.assertEqual(value, "Протокол №42.docx")
        lookup.assert_not_called()

    def test_suggest_default_filename_prefers_lookup_fio(self):
        app = _DummyActions()
        app._study_lookup_last_fio = "Иванов И.И."

        value = app._suggest_default_filename("42", r"C:\tpl\template.docx")

        self.assertEqual(value, "Иванов И.И. №42.docx")

    def test_suggest_default_filename_fetches_fio_from_lookup_service_when_cache_empty(self):
        app = _DummyActions()
        app._study_lookup_last_fio = ""
        app.study_no_var.set("42")
        app.excel_path_var.set(r"C:\data.xlsx")
        app.sheet_name_var.set("Лист1")
        app.use_active_sheet_var.set(True)
        app.column_mapping = {"study_no": "№ исследования"}
        app.column_start_cells = {"study_no": "A5"}

        with mock.patch("endohelper.ui.app_actions.os.path.exists", return_value=True), mock.patch(
            "endohelper.ui.app_actions.lookup_study_row",
            return_value=SimpleNamespace(fio="Петров П.П."),
        ) as lookup_mock:
            value = app._suggest_default_filename("42", r"C:\tpl\template.docx")

        self.assertEqual(value, "Петров П.П. №42.docx")
        self.assertEqual(app._study_lookup_last_fio, "Петров П.П.")
        lookup_mock.assert_called_once_with(
            excel_path=r"C:\data.xlsx",
            study_no="42",
            sheet_name="Лист1",
            use_active_sheet=True,
            column_map={"study_no": "№ исследования"},
            column_cells={"study_no": "A5"},
        )

    def test_refresh_study_no_suggestions_updates_combobox_values(self):
        app = _DummyActions()
        app.ent_no = mock.Mock()
        app.study_no_var.set("12")

        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            with open(excel_path, "wb") as f:
                f.write(b"x")
            app.excel_path_var.set(excel_path)

            with mock.patch(
                "endohelper.ui.app_actions_lookup.list_study_numbers",
                return_value=["123", "124", "99", "12A"],
            ):
                app.refresh_study_no_suggestions(limit=3)

        app.ent_no.configure.assert_called_once_with(values=["123", "124", "12A"])

    def test_refresh_study_no_suggestions_uses_cache_for_same_source(self):
        app = _DummyActions()
        app.ent_no = mock.Mock()
        app.study_no_var.set("1")

        with tempfile.TemporaryDirectory() as tmp:
            excel_path = os.path.join(tmp, "data.xlsx")
            with open(excel_path, "wb") as f:
                f.write(b"x")
            app.excel_path_var.set(excel_path)

            with mock.patch(
                "endohelper.ui.app_actions_lookup.list_study_numbers",
                return_value=["101", "102"],
            ) as list_mock:
                app.refresh_study_no_suggestions(limit=5)
                app.refresh_study_no_suggestions(limit=5)

        self.assertEqual(list_mock.call_count, 1)

    def test_refresh_study_no_suggestions_clears_values_for_blank_prefix(self):
        app = _DummyActions()
        app.ent_no = mock.Mock()
        app.study_no_var.set("")

        app.refresh_study_no_suggestions(limit=5)

        app.ent_no.configure.assert_called_once_with(values=[])

    def test_operation_request_reads_path_sheet_and_mapping_together(self):
        app = _DummyOperationActions()
        app.study_no_var.set("17")
        app.template_path_var.set("template.docx")
        app.operation_table_sources = [
            {"id": "source_1", "excel_path": "one.xlsx"},
            {"id": "source_2", "excel_path": "two.xlsx", "sheet_name": "Второй",
             "column_start_cells": {"study_no": "F2"}},
        ]
        app.get_selected_operation_base = mock.Mock(return_value={"table_source_id": "SOURCE_2"})
        with mock.patch("endohelper.ui.app_actions.os.path.exists", return_value=True):
            request = app._build_generation_request_context(True).request
        app.get_selected_operation_base.assert_called_once_with()
        self.assertEqual((request.excel_path, request.sheet_name), ("two.xlsx", "Второй"))
        self.assertEqual(request.column_cells, {"study_no": "F2"})

    def test_operation_context_uses_default_when_base_has_no_table_source_id(self):
        app = _DummyOperationActions()
        app.excel_path_var.set(r"D:\legacy.xlsx")
        app.sheet_name_var.set("Лист1")
        app.use_active_sheet_var.set(True)
        app.column_mapping = {"study_no": "№"}
        app.column_start_cells = {"study_no": "A5"}
        app.operation_table_sources = [
            {
                "id": "gastro_main",
                "title": "Гастро",
                "excel_path": r"D:\gastro.xlsx",
                "sheet_name": "G",
                "use_active_sheet": False,
                "column_mapping": {"study_no": "ID"},
                "column_start_cells": {"study_no": "B7"},
            }
        ]
        app.operation_table_sources.insert(0, {"id": "other", "excel_path": "other.xlsx"})
        app.operation_default_table_source_id = "GASTRO_MAIN"

        context = app._resolve_study_table_context()
        self.assertEqual(context["source_id"], "gastro_main")
        self.assertEqual(context["excel_path"], r"D:\gastro.xlsx")
        self.assertEqual(context["sheet_name"], "G")
        self.assertFalse(context["use_active_sheet"])
        self.assertEqual(context["column_mapping"], {"study_no": "ID"})
        self.assertEqual(context["column_start_cells"], {"study_no": "B7"})

    def test_validate_inputs_errors_when_operation_source_id_not_found(self):
        app = _DummyOperationActions()
        app.template_path_var.set(r"D:\template.docx")
        app.study_no_var.set("77")
        app.operation_table_sources = [
            {
                "id": "gastro_main",
                "title": "Гастро",
                "excel_path": r"D:\gastro.xlsx",
            }
        ]

        def _bad_base():
            value = _DummyOperationActions.get_selected_operation_base(app)
            value["table_source_id"] = "missing_source"
            return value

        app.get_selected_operation_base = _bad_base

        result = app._validate_inputs()

        self.assertIsNone(result)
        self.assertTrue(any("Источник таблицы не найден" in msg for msg in app._errors))

    def test_operation_without_sources_cannot_open_hidden_table(self):
        app = _DummyOperationActions()
        app.excel_path_var.set("legacy.xlsx")
        with self.assertRaisesRegex(ValueError, "настройках"):
            app._resolve_study_table_context()

    def test_operation_missing_binding_never_reads_another_journal(self):
        app = _DummyOperationActions()
        app.excel_path_var.set("legacy.xlsx")
        app.get_selected_operation_base = lambda: SimpleNamespace(table_source_id="source_2")
        for sources in ([], [{"id": "source_1", "excel_path": "other.xlsx"}],
                        [{"id": "source_2", "excel_path": ""}]):
            with self.subTest(sources=sources):
                app.operation_table_sources = sources
                with self.assertRaisesRegex(ValueError, "Файл 2"):
                    app._resolve_study_table_context()


if __name__ == "__main__":
    unittest.main()


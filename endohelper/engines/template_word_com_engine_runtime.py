from __future__ import annotations

import importlib
import os
import sys
from time import perf_counter
from contextlib import suppress
from typing import Dict


def _word_module():
    module_name = "endohelper.engines.template_word_com_placeholders"
    module = sys.modules.get(module_name)
    if module is None:
        module = importlib.import_module(module_name)
    return module


class WordComPlaceholderEngineRuntimeMixin:
    def _open_document_from_template(self, word, template_path: str):
        ext = os.path.splitext(template_path)[1].lower()
        if ext in (".dotx", ".dotm"):
            return word.Documents.Add(Template=template_path, NewTemplate=False)
        return word.Documents.Open(
            template_path,
            ReadOnly=True,
            AddToRecentFiles=False,
        )

    def _fill_once(
        self, template_path: str, out_path: str, fields: Dict[str, str], *, preview: bool = False
    ) -> None:
        mod = _word_module()
        started = perf_counter() if preview else 0.0
        mod._LOGGER.info("[word_engine.lifecycle] action=connect mode=%s", "preview" if preview else "fill")
        word = mod._get_word_app()
        connected = perf_counter() if preview else 0.0
        doc = None
        preview_opened = False
        ui_state = mod._capture_word_ui_state(word)

        try:
            mod._apply_quiet_word_ui_state(word)
            docs_before = mod._snapshot_open_docs(word)
            mod._LOGGER.info("[word_engine.lifecycle] action=open mode=%s", "preview" if preview else "fill")
            opened = self._open_document_from_template(word, template_path)
            if mod._safe_word_get(opened, "FullName") in docs_before:
                raise PermissionError("Закройте открытый шаблон в Word и повторите операцию.")
            doc = opened
            mod._LOGGER.info("[word_engine.lifecycle] action=opened")
            loaded = perf_counter() if preview else 0.0
            mod._remember_word_process(word)

            if not preview:
                try:
                    doc.Activate()
                except mod.WORD_COM_OPERATION_ERRORS:
                    pass

            mod._replace_placeholders_everywhere(doc, fields)

            if not preview:
                fmt = mod._word_file_format_from_ext(out_path)
                mod._LOGGER.info("[word_engine.lifecycle] action=save")
                mod._save_document(doc, out_path, fmt)
            else:
                filled = perf_counter()
                # Только исходное заполнение не требует сохранения при закрытии.
                # После ручной правки Word снова установит Saved=False.
                doc.Saved = True
                mod._remember_new_preview(word, doc, docs_before)
                mod._restore_word_ui_state(word, ui_state)
                mod._mark_interactive(word)
                word.DisplayAlerts = -1
                word.Visible = True
                preview_opened = True
                try:
                    doc.Activate()
                except mod.WORD_COM_OPERATION_ERRORS:
                    pass
                try:
                    word.Activate()
                except mod.WORD_COM_OPERATION_ERRORS:
                    pass
                mod._LOGGER.info(
                    "[preview] word connect_ms=%.0f load_ms=%.0f fill_ms=%.0f show_ms=%.0f",
                    (connected - started) * 1000, (loaded - connected) * 1000,
                    (filled - loaded) * 1000, (perf_counter() - filled) * 1000,
                )
        finally:
            if not preview_opened:
                mod._close_document_quietly(doc)
                mod._restore_word_ui_state(word, ui_state)

    def fill(self, template_path: str, out_path: str, fields: Dict[str, str]) -> None:
        mod = _word_module()
        _, out_path_for_word = mod._prepare_fill_paths(template_path, out_path)
        source = os.path.abspath(template_path)
        mod._word_paths.check_output_path(source, out_path)

        def _fill_operation():
            if os.path.splitext(source)[1].lower() in (".dotx", ".dotm"):
                # Documents.Add создаёт новый документ. У сохранённого результата
                # должна остаться действующая ссылка на присоединённый шаблон.
                self._fill_once(mod._shorten_out_path(source), out_path_for_word, fields)
            else:
                with mod._word_paths.working_template_copy(source) as copy:
                    self._fill_once(copy, out_path_for_word, fields)

        mod._run_with_word_rpc_retry(_fill_operation)

    def preview(self, template_path: str, fields: Dict[str, str]) -> None:
        mod = _word_module()
        template_path = os.path.abspath(template_path)
        if not os.path.exists(template_path):
            raise FileNotFoundError(f"Шаблон не найден: {template_path}")

        def _fill_preview_once() -> None:
            # Новый путь и при повторе после разрыва COM. DOT сохраняет полное
            # расширение для Documents.Add и живёт до закрытия предпросмотра.
            started = perf_counter()
            ext = os.path.splitext(template_path)[1].lower()
            copy = mod._prepare_preview_output_path(ext)
            try:
                mod._word_paths.copy_preview_source(template_path, copy)
                mod._LOGGER.info("[preview] word copy_ms=%.0f", (perf_counter() - started) * 1000)
                self._fill_once(copy, "", fields, preview=True)
            except Exception:
                mod._cleanup_preview_dir(os.path.dirname(os.path.realpath(copy)))
                raise

        mod._run_with_word_rpc_retry(_fill_preview_once)

    def print_template_dialog(self, template_path: str, fields: Dict[str, str]) -> bool:
        mod = _word_module()
        template_path = os.path.abspath(template_path)
        if not os.path.isfile(template_path):
            raise FileNotFoundError(f"Шаблон не найден: {template_path}")

        def _print_copy(template_for_word: str) -> None:
            mod._LOGGER.info("[print] stage=word")
            word = mod._get_word_app()
            ui_state = mod._capture_word_ui_state(word)
            docs_before = mod._snapshot_open_docs(word)
            options = mod._safe_word_get(word, "Options")
            print_background = mod._safe_word_get(options, "PrintBackground")
            doc = None
            try:
                mod._apply_quiet_word_ui_state(word)
                mod._LOGGER.info("[print] stage=open_copy")
                opened = self._open_document_from_template(word, template_for_word)
                opened_name = mod._safe_word_get(opened, "FullName") or mod._safe_word_get(opened, "Name")
                if opened_name in docs_before:
                    raise PermissionError("Закройте открытый шаблон в Word и повторите печать.")
                doc = opened
                mod._remember_word_process(word)
                mod._LOGGER.info("[print] stage=fill")
                mod._replace_placeholders_everywhere(doc, fields)
                mod._restore_word_ui_state(word, ui_state)
                if print_background is not None:
                    mod._safe_word_set(options, "PrintBackground", False)
                mod._mark_interactive(word)
                word.Visible = True
                doc.Activate()
                with suppress(*mod.WORD_COM_OPERATION_ERRORS):
                    word.Activate()
                mod._LOGGER.info("[print] stage=dialog")
                mod._show_print_dialog_with_fallback(word)
                mod._LOGGER.info("[print] stage=closed")
            finally:
                mod._close_document_quietly(doc)
                if print_background is not None:
                    mod._safe_word_set(options, "PrintBackground", print_background)
                mod._restore_word_ui_state(word, ui_state)

        def _print_once() -> None:
            mod._LOGGER.info("[print] stage=copy")
            with mod._word_paths.working_template_copy(template_path) as copy:
                _print_copy(copy)

        mod._run_with_word_rpc_retry(_print_once)
        return True

    def print_dialog(self, file_path: str) -> None:
        mod = _word_module()
        file_path = os.path.abspath(file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Файл для печати не найден: {file_path}")
        file_path_for_word = mod._maybe_short_path(file_path)
        context = mod._PrintDialogContext()

        def _show_print_dialog_once() -> None:
            mod._run_print_dialog_once(file_path_for_word, context)

        try:
            mod._run_with_word_rpc_retry(_show_print_dialog_once)
        finally:
            mod._cleanup_after_print_dialog(
                context.word,
                context.doc,
                context.docs_before,
                context.old_alerts,
                context.old_visible,
            )

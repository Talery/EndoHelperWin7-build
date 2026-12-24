from __future__ import annotations

from endohelper.ui.app_actions_generation_prepare import AppActionsGenerationPrepareMixin


class AppActionsGenerationSyncMixin(AppActionsGenerationPrepareMixin):
    def _generate_sync(self):
        module = self._app_actions_module()
        try:
            payload = self._prepare_payload(for_preview=False)
            if not payload:
                return

            init_dir = module.resolve_save_dialog_initial_dir(
                preferred_dir=self.default_save_dir_var.get(),
                fallback_dir=module.os.getcwd(),
                is_dir=module.os.path.isdir,
            )

            out_path = module.filedialog.asksaveasfilename(
                title="Сохранить протокол как…",
                initialdir=init_dir,
                initialfile=payload.default_filename,
                defaultextension=module.os.path.splitext(payload.default_filename)[1] or ".docx",
                filetypes=[
                    ("Документы", "*.docx *.docm *.dotx *.dotm *.odt"),
                    ("Word", "*.docx *.docm *.dotx *.dotm"),
                    ("LibreOffice", "*.odt"),
                    ("Все файлы", "*.*"),
                ],
            )
            if not out_path:
                self.log_info("Сохранение отменено.")
                return

            out_path = self._normalize(out_path)

            self.log_info("-" * 62)
            self.log_info("Формирование…")

            if not self._fill_and_save(payload.fields, out_path):
                return

            self.last_saved_file = out_path
            self.log_ok("Готово! Файл сохранён.")

        except Exception as e:
            self.log_err(f"Неожиданная ошибка при формировании: {e}")

    def _preview_sync(self):
        module = self._app_actions_module()
        try:
            payload = self._prepare_payload(for_preview=True)
            if not payload:
                return

            self.log_info("Открываю предпросмотр (документ не будет сохранён автоматически)…")

            template_path = self._normalize((self.template_path_var.get() or "").strip())
            try:
                module.preview_template_document(template_path, payload.fields)
            except ImportError as e:
                self.log_err(f"Не удалось импортировать preview_template_word: {e}")
                return
            self.log_ok("Предпросмотр открыт.")

        except Exception as e:
            self.log_err(f"Ошибка предпросмотра: {e}")

    def _print_last_sync(self):
        module = self._app_actions_module()
        try:
            payload = self._prepare_payload(for_preview=True)
            if not payload:
                return

            template_path = self._normalize((self.template_path_var.get() or "").strip())
            self._report_print_result(module.print_template_with_dialog(template_path, payload.fields))
        except Exception as exc:
            self.log_err(f"Не удалось открыть печать: {exc}")

    def _report_print_result(self, dialog_requested: bool) -> None:
        if dialog_requested:
            self.log_ok("Открыто окно печати.")
        else:
            self.log_info("Документ открыт. Для печати нажмите Ctrl+P в редакторе.")

    def _fill_and_save(self, fields: dict, out_path: str, *, template_path: str = "") -> bool:
        module = self._app_actions_module()
        resolved_template_path = self._normalize(
            template_path or (self.template_path_var.get() or "").strip()
        )

        try:
            module.fill_template_document(resolved_template_path, out_path, fields)
            return True
        except ImportError as e:
            self.log_err(f"Не удалось импортировать fill_template_word: {e}")
            return False
        except PermissionError:
            self.log_err("Нельзя сохранить файл (занят Word'ом). Закрой документ и попробуй снова.")
            return False
        except Exception as e:
            self.log_err(f"Ошибка при сохранении Word файла: {e}")
            return False

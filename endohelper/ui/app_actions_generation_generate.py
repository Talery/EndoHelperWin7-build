from endohelper.ui.app_actions_generation_preview import AppActionsGenerationPreviewMixin


class AppActionsGenerationGenerateMixin(AppActionsGenerationPreviewMixin):
    def generate(self):
        if getattr(self, "_busy_op_name", None):
            return
        compact = getattr(self, "_compact", None)
        if compact is not None and not compact.review.run("Сформировать"):
            return
        module = self._app_actions_module()
        if not self._has_background_worker():
            self._generate_sync()
            return

        snapshot = self._build_generation_snapshot(for_preview=False)
        if not snapshot:
            return

        init_dir = module.resolve_save_dialog_initial_dir(
            preferred_dir=self.default_save_dir_var.get(),
            fallback_dir=module.os.getcwd(),
            is_dir=module.os.path.isdir,
        )

        out_path = module.filedialog.asksaveasfilename(
            title="Сохранить протокол как…",
            initialdir=init_dir,
            initialfile=self._suggest_default_filename(snapshot["study_no"], snapshot["template_path"]),
            defaultextension=module.os.path.splitext(snapshot["template_path"])[1] or ".docx",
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

        def _target():
            fields = self._prepare_snapshot_fields(snapshot)
            module.fill_template_document(snapshot["template_path"], out_path, fields)
            return fields

        def _on_success(fields):
            for line in module.build_replacements_applied_log_lines(fields):
                self.log_info(line)
            self.last_saved_file = out_path
            self.log_ok("Готово! Файл сохранён.")

        def _on_error(exc):
            self.log_err(f"Неожиданная ошибка при формировании: {exc}")

        self._run_background("generate", _target, _on_success, _on_error)

    def generate_consent(self):
        if getattr(self, "_busy_op_name", None):
            return
        module = self._app_actions_module()
        snapshot = self._build_generation_snapshot(
            for_preview=True,
            template_var_name="consent_template_path_var",
            template_error_label="шаблон согласия",
        )
        if not snapshot:
            return

        self.log_info("Открываю окно печати согласия…")

        def _target():
            fields = self._prepare_snapshot_fields(snapshot)
            return module.print_template_with_dialog(snapshot["template_path"], fields)

        def _on_success(dialog_requested):
            if dialog_requested:
                self.log_ok("Окно печати согласия открыто.")
            else:
                self.log_info("Согласие открыто. Для печати нажмите Ctrl+P в редакторе.")

        def _on_error(exc):
            self.log_err(f"Не удалось открыть печать согласия: {exc}")

        self._run_background("print_consent", _target, _on_success, _on_error)

    def generate_batch(self, raw_study_numbers: str = "", max_items: int = 200):
        if getattr(self, "_busy_op_name", None):
            return
        module = self._app_actions_module()
        raw = str(raw_study_numbers or "").strip()
        if not raw:
            raw = str(getattr(self, "study_no_var").get() or "").strip()

        numbers = module.parse_batch_study_numbers(raw, max_items=max_items)
        if not numbers:
            self.log_err("Batch-генерация: укажите список номеров (например: 101,102,105-110).")
            try:
                self.focus_study_no()
            except Exception:
                pass
            return

        output_dir = module.resolve_save_dialog_initial_dir(
            preferred_dir=self.default_save_dir_var.get(),
            fallback_dir=module.os.getcwd(),
            is_dir=module.os.path.isdir,
        )
        output_dir = self._normalize(output_dir)
        if not module.os.path.isdir(output_dir):
            self.log_err(f"Batch-генерация: папка сохранения недоступна: {output_dir}")
            return

        original_study_no = str(getattr(self, "study_no_var").get() or "").strip()
        total = len(numbers)
        ok_count = 0
        fail_count = 0

        self.log_info("-" * 62)
        self.log_info(f"Batch-генерация: всего исследований {total}.")
        self._set_busy_state(True, op_name="generate_batch", op_id=0)
        try:
            for idx, study_no in enumerate(numbers, start=1):
                try:
                    self.study_no_var.set(study_no)
                except Exception:
                    pass

                self.log_info(f"[batch {idx}/{total}] Формирование")
                payload = self._prepare_payload(for_preview=False)
                if not payload:
                    fail_count += 1
                    continue

                out_path = module.os.path.join(output_dir, payload.default_filename)
                out_path = self._next_available_output_path(out_path)
                if not self._fill_and_save(payload.fields, out_path):
                    fail_count += 1
                    continue

                self.last_saved_file = out_path
                ok_count += 1
                self.log_ok("[batch] Файл сохранён.")
        finally:
            try:
                self.study_no_var.set(original_study_no)
            except Exception:
                pass
            self._set_busy_state(False, op_name="generate_batch", op_id=0)

        if fail_count:
            self.log_err(
                f"Batch-генерация завершена с ошибками: успешно {ok_count}, ошибок {fail_count}, всего {total}."
            )
        else:
            self.log_ok(f"Batch-генерация завершена: успешно {ok_count} из {total}.")

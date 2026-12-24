class AppMenuPickersSelectorsMixin:
    @staticmethod
    def _app_menu_pickers_module():
        from endohelper.ui import app_menu_pickers as app_menu_pickers_module

        return app_menu_pickers_module

    def open_sheet_selector(self):
        # Open sheet selector window.
        module = self._app_menu_pickers_module()
        table_path = self.excel_path_var.get().strip()
        if not table_path or not module.os.path.exists(table_path):
            self.log_err("Сначала выбери таблицу (.xlsx/.xlsm/.ods)")
            return

        try:
            selector_data = module.load_sheet_selector_data(table_path)
        except ValueError as e:
            self.log_err(str(e))
            return
        except Exception as e:
            self.log_err(f"Не удалось получить список листов: {e}")
            return

        names = selector_data.names
        is_excel = selector_data.is_excel

        owner = self._resolve_menu_owner()
        win = module.tk.Toplevel(owner)
        win.title("Лист таблицы")
        win.geometry("560x240")
        win.transient(owner)

        frm = module.ttk.Frame(win)
        frm.pack(fill="both", expand=True, padx=12, pady=12)

        module.ttk.Label(frm, text="Выбор листа по названию:").pack(anchor="w")

        cmb = module.ttk.Combobox(frm, values=names, state="readonly", width=70)
        cmb.pack(fill="x", pady=(6, 10))

        cmb.set(module.pick_initial_sheet_name(names, self.sheet_name_var.get()))

        class _BoolProxyVar:
            def __init__(self, value: bool):
                self._value = bool(value)
                self._callbacks = {}
                self._next_id = 0

            def get(self):
                return self._value

            def set(self, value):
                self._value = bool(value)
                for callback in list(self._callbacks.values()):
                    try:
                        callback()
                    except Exception:
                        pass

            def trace_add(self, _mode, callback):
                self._next_id += 1
                token = str(self._next_id)
                self._callbacks[token] = callback
                return token

            def trace_remove(self, _mode, token):
                self._callbacks.pop(str(token), None)

        ui_state = module.build_sheet_selector_ui_state(
            is_excel=is_excel,
            use_active_sheet=bool(self.use_active_sheet_var.get()),
        )
        try:
            local_use_active_sheet_var = module.tk.BooleanVar(master=win, value=ui_state.use_active_sheet)
        except Exception:
            local_use_active_sheet_var = _BoolProxyVar(ui_state.use_active_sheet)
        cmb.configure(state=ui_state.combobox_state)
        trace_token = None

        if ui_state.show_active_checkbox:
            chk = module.ttk.Checkbutton(
                frm, text="Использовать активный лист (Excel)", variable=local_use_active_sheet_var
            )
            chk.pack(anchor="w", pady=(4, 8))

            def sync_state():
                # Disable combobox when "use active sheet" is selected.
                synced = module.build_sheet_selector_ui_state(
                    is_excel=is_excel,
                    use_active_sheet=bool(local_use_active_sheet_var.get()),
                )
                cmb.configure(state=synced.combobox_state)

            trace_token = local_use_active_sheet_var.trace_add("write", lambda *_: sync_state())
            sync_state()

        def close_window():
            if trace_token:
                try:
                    local_use_active_sheet_var.trace_remove("write", trace_token)
                except Exception:
                    pass
            win.destroy()

        try:
            win.protocol("WM_DELETE_WINDOW", close_window)
        except Exception:
            pass

        def apply_and_close():
            # Apply selected sheet and close window.
            try:
                result = module.resolve_sheet_selection_save(
                    names=names,
                    chosen_sheet_name=cmb.get(),
                    use_active_sheet=bool(local_use_active_sheet_var.get()),
                    is_excel=is_excel,
                )
            except ValueError as e:
                self.log_err(str(e))
                return

            self.sheet_name_var.set(result.sheet_name)
            self.use_active_sheet_var.set(result.use_active_sheet)
            self.save_settings()
            self.log_ok(result.log_message)
            close_window()

        btns = module.ttk.Frame(frm)
        btns.pack(fill="x", pady=(10, 0))
        module.ttk.Button(btns, text="Сохранить", command=apply_and_close).pack(side="right")
        module.ttk.Button(btns, text="Отмена", command=close_window).pack(side="right", padx=(0, 8))
        return win

    def open_column_mapping(self):
        # Open window for table column mapping.
        module = self._app_menu_pickers_module()
        try:
            from endohelper.ui.windows import ColumnMappingWindow
        except Exception as e:
            self.log_err(f"Не удалось импортировать окно сопоставления колонок: {e}")
            return

        table_path = self.excel_path_var.get()
        sheet_name = self.sheet_name_var.get()
        use_active_sheet = bool(self.use_active_sheet_var.get())
        current_mapping = getattr(self, "column_mapping", {})
        current_cells = getattr(self, "column_start_cells", {})
        table_exists = bool(str(table_path or "").strip()) and module.os.path.exists(str(table_path or "").strip())

        info_message = None
        headers = []
        if not table_exists:
            data = module.build_column_mapping_dialog_data(
                table_path=table_path,
                sheet_name=sheet_name,
                use_active_sheet=use_active_sheet,
                current_mapping=current_mapping,
                current_cells=current_cells,
                path_exists=module.os.path.exists,
                get_table_headers=lambda *_args, **_kwargs: [],
            )
            headers = data.headers
            current_mapping = data.current_mapping
            current_cells = data.current_cells
            info_message = data.info_message
            if data.info_message:
                self.log_info(data.info_message)
        else:
            info_message = "Загружаю заголовки таблицы…"

        def on_save(new_map: dict, new_cells: dict = None):
            # Save column mapping.
            mapping, cells = module.resolve_column_mapping_save(
                current_cells=getattr(self, "column_start_cells", {}),
                new_mapping=new_map,
                new_cells=new_cells,
            )
            self.column_mapping = mapping
            self.column_start_cells = cells
            queue_lookup = getattr(self, "queue_study_lookup", None)
            if callable(queue_lookup):
                queue_lookup()
            self.save_settings()
            self.log_ok("Соответствие колонок сохранено.")

        owner = self._resolve_menu_owner()
        win = ColumnMappingWindow(
            owner,
            headers=headers,
            current_mapping=current_mapping,
            current_cells=current_cells,
            on_save=on_save,
            info_message=info_message,
        )
        if not table_exists:
            return win

        def _load_dialog_data():
            from endohelper.ui.app_utils import get_table_headers

            return module.build_column_mapping_dialog_data(
                table_path=table_path,
                sheet_name=sheet_name,
                use_active_sheet=use_active_sheet,
                current_mapping=current_mapping,
                current_cells=current_cells,
                path_exists=module.os.path.exists,
                get_table_headers=get_table_headers,
            )

        def _apply_dialog_data(data):
            try:
                if not win.winfo_exists():
                    return
            except Exception:
                pass
            apply_headers = getattr(win, "set_headers", None)
            if callable(apply_headers):
                apply_headers(data.headers, info_message=data.info_message)
            if data.info_message:
                self.log_info(data.info_message)

        def _handle_dialog_error(exc):
            try:
                if not win.winfo_exists():
                    return
            except Exception:
                pass
            apply_headers = getattr(win, "set_headers", None)
            if callable(apply_headers):
                apply_headers([], info_message="Не удалось загрузить заголовки таблицы.")
            self.log_err(f"Не удалось загрузить заголовки таблицы: {exc}")

        worker = None
        services = getattr(self, "services", None)
        if services is not None:
            worker = getattr(services, "background_worker", None)
        if worker is None:
            worker = getattr(self, "background_worker", None)

        if worker is not None and hasattr(worker, "submit"):
            worker.submit("column_mapping_headers", _load_dialog_data, _apply_dialog_data, _handle_dialog_error)
            return win

        def _load_sync():
            try:
                _apply_dialog_data(_load_dialog_data())
            except Exception as exc:
                _handle_dialog_error(exc)

        run_later = getattr(owner, "after", None)
        if callable(run_later):
            run_later(10, _load_sync)
        else:
            _load_sync()
        return win

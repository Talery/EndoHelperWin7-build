from tkinter import ttk

from endohelper.core.services.hotkeys_service import HOTKEY_ACTIONS, HOTKEY_ACTION_LABELS


class SettingsHubViewTabsMixin:
    def _build_data_tab(self, parent: ttk.Frame) -> None:
        body = ttk.LabelFrame(parent, text="Данные")
        body.pack(fill="x", padx=10, pady=(10, 6))

        is_operation_mode = str(getattr(self, "_mode_kind", "") or "").strip().lower() == "operation"
        if is_operation_mode:
            self._build_operation_sources_block(body, parent)
            return

        self._build_path_row(
            body,
            key="excel_path",
            title="Файл таблицы",
            variable=self.excel_path_var,
            pick_command=self._pick_excel_path,
            open_command=lambda: self._open_current_path(self.excel_path_var, prefer_parent=True),
            reset_command=lambda: self.excel_path_var.set(""),
            tab=self._tab_data or parent,
            search_terms=("excel", "таблица", "файл таблицы", "выбор таблицы"),
        )

        sheet_box = ttk.LabelFrame(body, text="Лист и колонки")
        sheet_box.pack(fill="x", pady=(8, 0))

        ttk.Label(sheet_box, textvariable=self._sheet_summary_var, foreground="#444").pack(
            anchor="w", padx=10, pady=(8, 4)
        )
        row = ttk.Frame(sheet_box)
        row.pack(fill="x", padx=10, pady=(0, 8))
        btn_sheet = ttk.Button(row, text="Лист таблицы...", command=self._open_sheet_selector_action)
        btn_sheet.pack(side="left")
        btn_columns = ttk.Button(row, text="Соответствие колонок...", command=self._open_column_mapping_action)
        btn_columns.pack(side="left", padx=(8, 0))
        self._register_search_target(
            tab=self._tab_data or parent,
            keywords=("лист", "лист таблицы", "активный лист", "sheet"),
            focus_callback=lambda: self._focus_widget(btn_sheet),
        )
        self._register_search_target(
            tab=self._tab_data or parent,
            keywords=("колонки", "соответствие колонок", "адрес", "address", "column mapping"),
            focus_callback=lambda: self._focus_widget(btn_columns),
        )

    def _build_operation_sources_block(self, body: ttk.Frame, parent: ttk.Frame) -> None:
        box = ttk.LabelFrame(body, text="Таблицы для баз операций")
        box.pack(fill="both", expand=True, pady=(0, 0))

        ttk.Label(
            box,
            text="Выберите до трёх журналов. Назначьте нужный каждой базе в «Редактор» → «Базы операций».",
            foreground="#555",
        ).pack(anchor="w", padx=10, pady=(8, 0))

        for index, variable in enumerate(getattr(self, "operation_source_excel_vars", []) or []):
            slot_title = self._operation_source_slot_title(index)
            title = self._operation_table_sources[index]["title"]
            label = slot_title if title == slot_title else f"{slot_title} — {title}"
            slot_box = ttk.LabelFrame(box, text=label)
            slot_box.pack(fill="x", padx=10, pady=(8 if index == 0 else 6, 0))
            self._build_path_row(
                slot_box,
                key=self._operation_source_status_key(index),
                title="Файл таблицы",
                variable=variable,
                pick_command=lambda idx=index: self._pick_operation_source_excel_path(idx),
                open_command=lambda idx=index: self._open_operation_source_path(idx),
                reset_command=lambda idx=index: self._delete_operation_source(idx),
                tab=self._tab_data or parent,
                search_terms=(
                    "журнал",
                    "таблицы операции",
                    "база операции",
                    f"файл {index + 1}",
                    f"таблица {index + 1}",
                ),
            )

            ttk.Label(
                slot_box,
                textvariable=self.operation_source_sheet_summary_vars[index],
                foreground="#444",
            ).pack(anchor="w", padx=14, pady=(0, 4))

            tools = ttk.Frame(slot_box)
            tools.pack(fill="x", padx=14, pady=(0, 8))
            btn_sheet = ttk.Button(
                tools,
                text="Лист таблицы...",
                command=lambda idx=index: self._open_operation_source_sheet_selector(idx),
            )
            btn_sheet.pack(side="left")
            btn_columns = ttk.Button(
                tools,
                text="Соответствие колонок...",
                command=lambda idx=index: self._edit_operation_source_column_mapping(idx),
            )
            btn_columns.pack(side="left", padx=(8, 0))

            self._register_search_target(
                tab=self._tab_data or parent,
                keywords=(f"лист файла {index + 1}", f"лист таблицы {index + 1}", "лист базы операции"),
                focus_callback=lambda widget=btn_sheet: self._focus_widget(widget),
            )
            self._register_search_target(
                tab=self._tab_data or parent,
                keywords=(
                    f"колонки файла {index + 1}",
                    f"соответствие колонок {index + 1}",
                    "адрес",
                    "address",
                    "column mapping",
                ),
                focus_callback=lambda widget=btn_columns: self._focus_widget(widget),
            )

    def _build_templates_tab(self, parent: ttk.Frame) -> None:
        body = ttk.LabelFrame(parent, text="Шаблоны")
        body.pack(fill="x", padx=10, pady=6)

        self._build_path_row(
            body,
            key="template_path",
            title="Файл шаблона протокола",
            variable=self.template_path_var,
            pick_command=self._pick_template_path,
            open_command=lambda: self._open_current_path(self.template_path_var, prefer_parent=True),
            reset_command=lambda: self.template_path_var.set(""),
            tab=self._tab_templates or parent,
            search_terms=("шаблон", "файл шаблона", "протокол", "docx", "odt", "template"),
        )
        self._build_path_row(
            body,
            key="consent_template_path",
            title="Файл шаблона согласия",
            variable=self.consent_template_path_var,
            pick_command=self._pick_consent_template_path,
            open_command=lambda: self._open_current_path(self.consent_template_path_var, prefer_parent=True),
            reset_command=lambda: self.consent_template_path_var.set(""),
            tab=self._tab_templates or parent,
            search_terms=("согласие", "шаблон согласия", "consent", "agreement", "docx", "odt"),
        )
        self._build_path_row(
            body,
            key="texts_dir",
            title="Папка txt протокола",
            variable=self.texts_dir_var,
            pick_command=self._pick_texts_dir,
            open_command=lambda: self._open_current_path(self.texts_dir_var, prefer_parent=False),
            reset_command=lambda: self.texts_dir_var.set(""),
            tab=self._tab_templates or parent,
            search_terms=("папка txt", "txt протокола", "тексты протокола", "texts dir"),
        )

        tools_row = ttk.Frame(body)
        tools_row.pack(fill="x", pady=(8, 0))
        btn_placeholder_info = ttk.Button(
            tools_row,
            text="Список полей шаблона…",
            command=self._show_placeholder_reference,
        )
        btn_placeholder_info.pack(side="right")
        self._register_search_target(
            tab=self._tab_templates or parent,
            keywords=("плейсхолдер", "плейсхолдеры", "placeholder", "переменные шаблона", "инфо"),
            focus_callback=lambda: self._focus_widget(btn_placeholder_info),
        )

    def _build_save_tab(self, parent: ttk.Frame) -> None:
        body = ttk.LabelFrame(parent, text="Сохранение")
        body.pack(fill="x", padx=10, pady=6)
        self._build_path_row(
            body,
            key="default_save_dir",
            title="Папка сохранения по умолчанию",
            variable=self.default_save_dir_var,
            pick_command=self._pick_default_save_dir,
            open_command=lambda: self._open_current_path(self.default_save_dir_var, prefer_parent=False),
            reset_command=lambda: self.default_save_dir_var.set(""),
            tab=self._tab_save or parent,
            search_terms=("сохранение", "папка сохранения", "default save dir", "output"),
        )

        options_row = ttk.Frame(body)
        options_row.pack(fill="x", pady=(6, 2))
        dragdrop_check = ttk.Checkbutton(
            options_row,
            text="Перетаскивать пункты заключения мышью",
            variable=self.conclusion_dragdrop_enabled_var,
        )
        dragdrop_check.pack(anchor="w", padx=(10, 0))
        self._register_search_target(
            tab=self._tab_save or parent,
            keywords=("drag and drop", "перетаскивание", "заключение", "пункты заключения"),
            focus_callback=lambda: self._focus_widget(dragdrop_check),
        )

    def _build_hotkeys_tab(self, parent: ttk.Frame) -> None:
        hotkeys_box = ttk.LabelFrame(parent, text="Горячие клавиши")
        hotkeys_box.pack(fill="x", padx=10, pady=(10, 6))
        ttk.Label(
            hotkeys_box,
            text="Формат: Ctrl+S, Ctrl+Shift+S, F5. Применится к главному окну и новым окнам редактора.",
            foreground="#666",
        ).pack(anchor="w", padx=10, pady=(8, 4))

        for action in HOTKEY_ACTIONS:
            row = ttk.Frame(hotkeys_box)
            row.pack(fill="x", padx=10, pady=2)
            label = HOTKEY_ACTION_LABELS.get(action, action)
            ttk.Label(row, text=f"{label}:", width=28).pack(side="left")
            entry = ttk.Entry(row, textvariable=self._hotkey_vars[action])
            entry.pack(side="left", fill="x", expand=True)
            self._register_search_target(
                tab=self._tab_hotkeys or parent,
                keywords=("горячие клавиши", "hotkeys", action, label),
                focus_callback=lambda widget=entry: self._focus_widget(widget),
            )

    def _build_profiles_tab(self, parent: ttk.Frame) -> None:
        body = ttk.Frame(parent)
        body.pack(fill="both", expand=True, padx=12, pady=12)

        ttk.Label(body, text="Импорт/экспорт профилей", foreground="#444").pack(anchor="w", pady=(0, 8))
        row = ttk.Frame(body)
        row.pack(fill="x")
        btn_export_active = ttk.Button(row, text="Экспорт текущего профиля...", command=self._run_export_active)
        btn_export_active.pack(side="left")
        btn_export_all = ttk.Button(row, text="Экспорт всех профилей...", command=self._run_export_all)
        btn_export_all.pack(side="left", padx=(8, 0))
        btn_import = ttk.Button(row, text="Импорт профиля/пакета...", command=self._run_import_bundle)
        btn_import.pack(side="left", padx=(8, 0))
        self._register_search_target(
            tab=self._tab_profiles or parent,
            keywords=("экспорт", "экспорт профиля", "bundle export"),
            focus_callback=lambda: self._focus_widget(btn_export_active),
        )
        self._register_search_target(
            tab=self._tab_profiles or parent,
            keywords=("экспорт всех", "все профили", "bundle export all"),
            focus_callback=lambda: self._focus_widget(btn_export_all),
        )
        self._register_search_target(
            tab=self._tab_profiles or parent,
            keywords=("импорт", "импорт профиля", "bundle import"),
            focus_callback=lambda: self._focus_widget(btn_import),
        )

from tkinter import ttk

from endohelper.core.services.bundle_import import (
    IMPORT_SCOPE_DOC_ASSETS,
    IMPORT_SCOPE_REPLACEMENTS,
    IMPORT_SCOPE_SETTINGS,
    IMPORT_SCOPE_TEXTS,
)


class ImportPreviewUIMixin:
    def _build_ui(self):
        top = ttk.Frame(self)
        top.pack(fill="x", padx=12, pady=(10, 6))

        ttk.Label(top, textvariable=self._summary_var, foreground="#333").pack(anchor="w")

        scope_row = ttk.LabelFrame(self, text="Что импортировать")
        scope_row.pack(fill="x", padx=12, pady=(2, 8))

        checks = [
            (IMPORT_SCOPE_SETTINGS, "Настройки профилей"),
            (IMPORT_SCOPE_REPLACEMENTS, "Замены"),
            (IMPORT_SCOPE_TEXTS, "Тексты протоколов"),
            (IMPORT_SCOPE_DOC_ASSETS, "Шаблоны doc (assets/doc)"),
        ]
        for idx, (scope, label) in enumerate(checks):
            ttk.Checkbutton(
                scope_row,
                text=label,
                variable=self._scope_vars[scope],
                command=self._on_scope_changed,
            ).grid(row=0, column=idx, sticky="w", padx=(10 if idx == 0 else 14, 0), pady=8)

        tree_wrap = ttk.Frame(self)
        tree_wrap.pack(fill="both", expand=True, padx=12, pady=(2, 10))

        columns = ("profile", "scope", "key", "action", "current", "incoming")
        self.tree = ttk.Treeview(tree_wrap, columns=columns, show="headings")
        self.tree.heading("profile", text="Профиль")
        self.tree.heading("scope", text="Область")
        self.tree.heading("key", text="Ключ")
        self.tree.heading("action", text="Изм.")
        self.tree.heading("current", text="Текущее")
        self.tree.heading("incoming", text="В пакете")

        self.tree.column("profile", width=120, anchor="w", stretch=False)
        self.tree.column("scope", width=120, anchor="w", stretch=False)
        self.tree.column("key", width=260, anchor="w")
        self.tree.column("action", width=70, anchor="center", stretch=False)
        self.tree.column("current", width=260, anchor="w")
        self.tree.column("incoming", width=260, anchor="w")

        ysb = ttk.Scrollbar(tree_wrap, orient="vertical", command=self.tree.yview)
        xsb = ttk.Scrollbar(tree_wrap, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        ysb.grid(row=0, column=1, sticky="ns")
        xsb.grid(row=1, column=0, sticky="ew")
        tree_wrap.rowconfigure(0, weight=1)
        tree_wrap.columnconfigure(0, weight=1)

        btns = ttk.Frame(self)
        btns.pack(fill="x", padx=12, pady=(0, 12))
        ttk.Button(btns, text="Отмена", command=self._on_cancel).pack(side="right")
        self._apply_btn = ttk.Button(btns, text="Применить импорт", command=self._on_apply)
        self._apply_btn.pack(side="right", padx=(0, 8))

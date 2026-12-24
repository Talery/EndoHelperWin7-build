from tkinter import ttk


class ReplacementsWindowViewMixin:
    def _build_ui(self):
        # Построить UI окна замен.
        pad = {"padx": 10, "pady": 8}

        info = ttk.Label(
            self,
            text=("Здесь задаются замены по точному совпадению.\n"
                  "Пример: 'Глазков' → 'Глазков В.А.'"),
        )
        info.pack(fill="x", **pad)

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=10, pady=8)

        self.tab_device = self._make_tab()
        self.tab_doctor = self._make_tab()
        self.tab_nurse = self._make_tab()

        self.nb.add(self.tab_device["frame"], text="Аппараты (№_аппарата)")
        self.nb.add(self.tab_doctor["frame"], text="Врачи")
        self.nb.add(self.tab_nurse["frame"], text="Медсестры")

        frm_btn = ttk.Frame(self)
        frm_btn.pack(fill="x", padx=10, pady=(0, 10))
        ttk.Button(frm_btn, text="Сохранить", command=self.save).pack(side="right", padx=6)
        ttk.Button(frm_btn, text="Закрыть", command=self.destroy).pack(side="right", padx=6)

    def _make_tab(self):
        # Создать вкладку для таблицы замен.
        frame = ttk.Frame(self.nb)

        tree = ttk.Treeview(frame, columns=("from", "to"), show="headings", height=14)
        tree.heading("from", text="Если в Excel (точно)")
        tree.heading("to", text="То подставить в Word")
        tree.column("from", width=250, anchor="w")
        tree.column("to", width=450, anchor="w")
        tree.pack(fill="both", expand=True, padx=10, pady=(10, 6))

        frm_add = ttk.Frame(frame)
        frm_add.pack(fill="x", padx=10, pady=6)

        ttk.Label(frm_add, text="Excel:").pack(side="left")
        ent_from = ttk.Entry(frm_add, width=22)
        ent_from.pack(side="left", padx=6)
        self._bind_ctrl_shortcuts(ent_from)

        ttk.Label(frm_add, text="→ Word:").pack(side="left")
        ent_to = ttk.Entry(frm_add)
        ent_to.pack(side="left", padx=6, fill="x", expand=True)
        self._bind_ctrl_shortcuts(ent_to)

        ttk.Button(
            frm_add,
            text="Добавить/обновить",
            command=lambda: self._add_or_update(tree, ent_from, ent_to),
        ).pack(side="left", padx=6)

        ttk.Button(
            frm_add,
            text="Удалить выбранное",
            command=lambda: self._delete_selected(tree),
        ).pack(side="left", padx=6)

        def on_double_click(_evt):
            # Заполнить поля ввода значениями выбранной строки.
            item = tree.focus()
            if not item:
                return
            vals = tree.item(item, "values")
            if len(vals) == 2:
                ent_from.delete(0, "end")
                ent_to.delete(0, "end")
                ent_from.insert(0, vals[0])
                ent_to.insert(0, vals[1])

        tree.bind("<Double-1>", on_double_click)
        return {"frame": frame, "tree": tree}

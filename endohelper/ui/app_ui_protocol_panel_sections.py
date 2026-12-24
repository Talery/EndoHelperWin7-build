from tkinter import ttk

from endohelper.ui.app_ui_protocol_panel_conclusion import AppUIProtocolPanelConclusionMixin
from endohelper.ui.widgets import CollapsibleSection


class AppUIProtocolPanelSectionsMixin(AppUIProtocolPanelConclusionMixin):
    def _build_protocol_panel(self, root):
        # Protocol texts and modules panel.
        frm_proto = ttk.Frame(root)
        frm_proto.pack(fill="both", expand=True, pady=8)

        section_titles = {}
        titles_getter = getattr(self, "_get_section_titles", None)
        if callable(titles_getter):
            try:
                section_titles = titles_getter() or {}
            except Exception:
                section_titles = {}

        self.sec_esophagus = CollapsibleSection(frm_proto, section_titles.get("esophagus", "Пищевод"))
        self.sec_esophagus.pack(fill="x", padx=10, pady=(10, 6))
        self._build_section_ui(
            section_name="esophagus",
            parent=self.sec_esophagus.body,
            combo_var=self.esophagus_choice,
            on_select=self.on_esophagus_select,
            on_modules_changed=lambda: self.on_modules_changed("esophagus"),
            set_text_widget=lambda w: setattr(self, "txt_esophagus", w),
            set_combo_widget=lambda w: setattr(self, "cmb_esophagus", w),
            set_modules_frame=lambda w: setattr(self, "frm_esophagus_modules", w),
            set_modules_section=lambda w: setattr(self, "sec_esophagus_modules", w),
        )

        self.sec_stomach = CollapsibleSection(frm_proto, section_titles.get("stomach", "Желудок"))
        self.sec_stomach.pack(fill="x", padx=10, pady=6)
        self._build_section_ui(
            section_name="stomach",
            parent=self.sec_stomach.body,
            combo_var=self.stomach_choice,
            on_select=self.on_stomach_select,
            on_modules_changed=lambda: self.on_modules_changed("stomach"),
            set_text_widget=lambda w: setattr(self, "txt_stomach", w),
            set_combo_widget=lambda w: setattr(self, "cmb_stomach", w),
            set_modules_frame=lambda w: setattr(self, "frm_stomach_modules", w),
            set_modules_section=lambda w: setattr(self, "sec_stomach_modules", w),
        )

        self.sec_duodenum = CollapsibleSection(
            frm_proto,
            section_titles.get("duodenum", "Двенадцатиперстная кишка"),
        )
        self.sec_duodenum.pack(fill="x", padx=10, pady=6)
        self._build_section_ui(
            section_name="duodenum",
            parent=self.sec_duodenum.body,
            combo_var=self.duodenum_choice,
            on_select=self.on_duodenum_select,
            on_modules_changed=lambda: self.on_modules_changed("duodenum"),
            set_text_widget=lambda w: setattr(self, "txt_duodenum", w),
            set_combo_widget=lambda w: setattr(self, "cmb_duodenum", w),
            set_modules_frame=lambda w: setattr(self, "frm_duodenum_modules", w),
            set_modules_section=lambda w: setattr(self, "sec_duodenum_modules", w),
        )

        self.sec_conclusion = CollapsibleSection(frm_proto, "Заключение")
        self.sec_conclusion.pack(fill="x", padx=10, pady=(6, 10))
        self._build_conclusion_ui(self.sec_conclusion.body)
        self._apply_protocol_section_visibility(getattr(self, "_get_visible_sections", lambda: ())())

    def _build_section_ui(
        self,
        section_name,
        parent,
        combo_var,
        on_select,
        on_modules_changed,
        set_text_widget,
        set_combo_widget,
        set_modules_frame,
        set_modules_section,
    ):
        # Unified section builder (base + modules + text).
        base_row = ttk.Frame(parent)
        base_row.pack(fill="x", padx=6, pady=6)

        ttk.Label(base_row, text="База:").pack(side="left", padx=(0, 6))
        cmb = ttk.Combobox(base_row, textvariable=combo_var, state="readonly")
        cmb.pack(side="left", fill="x", expand=True)
        cmb.bind("<<ComboboxSelected>>", lambda _e: on_select())
        set_combo_widget(cmb)
        self._base_rows_by_section[section_name] = base_row

        mods_block = ttk.Frame(parent)
        mods_block.pack(fill="x", padx=6, pady=(0, 6))
        setattr(base_row, "_pack_before_primary", mods_block)
        ttk.Label(mods_block, text="Доп. находки:", foreground="#555").pack(anchor="w", pady=(0, 4))
        frm_mods = ttk.Frame(mods_block)
        frm_mods.pack(fill="x")
        set_modules_frame(frm_mods)
        set_modules_section(mods_block)

        text_row = ttk.Frame(parent)
        text_row.pack(fill="x", padx=6, pady=(6, 2))
        txt_label = ttk.Label(text_row, text="Текст (можно редактировать):")
        txt_label.pack(side="left")
        btn_reset = ttk.Button(
            text_row,
            text="Сбросить",
            width=10,
            command=lambda sec=section_name: self.reset_protocol_section_defaults(sec),
        )
        btn_reset.pack(side="right")
        attach_tooltip = getattr(self, "_attach_tooltip", None)
        if callable(attach_tooltip):
            try:
                attach_tooltip(btn_reset, "Сбросить только этот отдел и восстановить его значения по умолчанию.")
            except Exception:
                pass
        setattr(base_row, "_pack_before_fallback", text_row)
        setattr(mods_block, "_pack_before", text_row)
        txt = self._create_scrolled_text(parent, height=5)
        txt.bind("<KeyRelease>", lambda _e, sec=section_name: self.on_text_edited(section=sec))
        set_text_widget(txt)

        setattr(txt, "_on_modules_changed", on_modules_changed)

    def apply_base_visibility(self):
        compact = getattr(self, "_compact", None)
        if compact is not None:
            compact.show_bases()
            return
        # Show or hide the base combobox row per section.
        show_by_section = {
            "esophagus": True,
            "stomach": True,
            "duodenum": True,
        }
        for section, var_name in (
            ("esophagus", "show_base_esophagus_var"),
            ("stomach", "show_base_stomach_var"),
            ("duodenum", "show_base_duodenum_var"),
        ):
            try:
                show_by_section[section] = bool(getattr(self, var_name).get())
            except Exception:
                pass

        for section, row in (getattr(self, "_base_rows_by_section", {}) or {}).items():
            show_base = bool(show_by_section.get(section, True))
            try:
                if show_base:
                    if not row.winfo_manager():
                        before_widget = None
                        for anchor_name in ("_pack_before_primary", "_pack_before_fallback"):
                            candidate = getattr(row, anchor_name, None)
                            if candidate is None:
                                continue
                            try:
                                if bool(candidate.winfo_manager()):
                                    before_widget = candidate
                                    break
                            except Exception:
                                continue
                        pack_kwargs = {"fill": "x", "padx": 6, "pady": 6}
                        if before_widget is not None:
                            pack_kwargs["before"] = before_widget
                        row.pack(**pack_kwargs)
                else:
                    if row.winfo_manager():
                        row.pack_forget()
            except Exception:
                pass

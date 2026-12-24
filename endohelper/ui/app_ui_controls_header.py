from tkinter import ttk

from endohelper.ui.app_ui_controls_run_panel import AppUIControlsRunPanelMixin


class AppUIControlsHeaderMixin(AppUIControlsRunPanelMixin):
    def _build_protocol_header(self, root):
        # Header line and quick actions for protocol block.
        left = ttk.Frame(root)
        left.pack(side="left")

        title = "Текст эндоскопического протокола"
        title_getter = getattr(self, "_get_protocol_title", None)
        if callable(title_getter):
            try:
                title = title_getter()
            except Exception:
                pass
        self.protocol_title_label = ttk.Label(left, text=title)
        self.protocol_title_label.pack(side="left", padx=(0, 10))

        btns = ttk.Frame(left)
        btns.pack(side="left")
        btn_width = 11
        btn_collapse = ttk.Button(btns, text="Свернуть", width=btn_width, command=self.collapse_protocol_sections)
        btn_collapse.pack(side="left", padx=4)
        self._attach_tooltip(btn_collapse, "Свернуть все секции протокола.")
        btn_expand = ttk.Button(btns, text="Развернуть", width=btn_width, command=self.expand_protocol_sections)
        btn_expand.pack(side="left", padx=4)
        self._attach_tooltip(btn_expand, "Развернуть все секции протокола.")
        btn_reset = ttk.Button(btns, text="Сбросить все", width=12, command=self.reset_protocol_defaults)
        btn_reset.pack(side="left", padx=4)
        self._attach_tooltip(
            btn_reset,
            "Сбросить выбор модулей и восстановить значения по умолчанию во всех отделах.",
        )

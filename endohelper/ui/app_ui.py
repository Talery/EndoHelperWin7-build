import tkinter as tk
from tkinter import ttk

from endohelper.ui.app_ui_controls import AppUIControlsMixin
from endohelper.ui.app_ui_log import AppUILogMixin
from endohelper.ui.app_ui_profiles import AppUIProfilesMixin
from endohelper.ui.app_ui_protocol_panel import AppUIProtocolPanelMixin
from endohelper.ui.widgets import ScrollableFrame


class AppUIMixin(AppUILogMixin, AppUIProfilesMixin, AppUIControlsMixin, AppUIProtocolPanelMixin):
    PROTOCOL_LOG_TOP_MIN_HEIGHT = 260
    PROTOCOL_LOG_BOTTOM_MIN_HEIGHT = 100
    PROTOCOL_LOG_BOTTOM_DEFAULT_HEIGHT = 140

    def build_ui(self):
        import os

        if os.environ.get("ENDOHELPER_CLASSIC") != "1":
            from endohelper.ui.compact_workspace import CompactWorkspace

            self._compact = CompactWorkspace(self)
            self._compact.build()
            return
        # Build all UI panels.
        self._tooltips = []
        self.build_menu()

        self.profile_panel_host = ttk.Frame(self)
        self.profile_panel_host.pack(fill="x", padx=10, pady=(10, 0))
        self._build_profile_panel(self.profile_panel_host)

        self.run_panel_host = ttk.Frame(self)
        self.run_panel_host.pack(fill="x", padx=10, pady=(6, 0))
        self._build_run_panel(self.run_panel_host)

        self.protocol_header_host = ttk.Frame(self)
        self.protocol_header_host.pack(fill="x", padx=10, pady=(6, 0))
        self._build_protocol_header(self.protocol_header_host)

        self.workspace_pane = tk.PanedWindow(
            self,
            orient="vertical",
            sashwidth=6,
            sashrelief="raised",
            borderwidth=0,
            relief="flat",
        )
        self.workspace_pane.pack(fill="both", expand=True, padx=10, pady=(6, 10))

        self.protocol_body_host = ttk.Frame(self.workspace_pane)
        self.log_panel_host = ttk.Frame(self.workspace_pane)
        self.workspace_pane.add(
            self.protocol_body_host,
            stretch="always",
            minsize=self.PROTOCOL_LOG_TOP_MIN_HEIGHT,
        )
        self.workspace_pane.add(
            self.log_panel_host,
            stretch="never",
            minsize=self.PROTOCOL_LOG_BOTTOM_MIN_HEIGHT,
        )

        self.scroll = ScrollableFrame(self.protocol_body_host)
        self.scroll.pack(fill="both", expand=True)
        root = self.scroll.inner

        self._base_rows_by_section = {}
        self._build_protocol_panel(root)
        try:
            self.scroll.set_block_up_scroll_predicate(self._should_block_protocol_scroll_up)
        except Exception:
            pass
        self.apply_base_visibility()

        self._build_log_panel(self.log_panel_host)
        self._apply_protocol_log_splitter_defaults()

        self.refresh_profile_ui()

    def _apply_protocol_log_splitter_defaults(self):
        pane = getattr(self, "workspace_pane", None)
        if pane is None:
            return

        def _place():
            try:
                pane.update_idletasks()
                total_height = int(pane.winfo_height())
                screen_height = int(self.winfo_screenheight())
            except Exception:
                return
            if total_height <= 0:
                return
            compact_bottom = 120 if screen_height <= 1024 else self.PROTOCOL_LOG_BOTTOM_DEFAULT_HEIGHT
            target_y = max(
                self.PROTOCOL_LOG_TOP_MIN_HEIGHT,
                total_height - compact_bottom,
            )
            try:
                pane.sash_place(0, 0, int(target_y))
            except Exception:
                pass

        try:
            self.after(80, _place)
        except Exception:
            _place()

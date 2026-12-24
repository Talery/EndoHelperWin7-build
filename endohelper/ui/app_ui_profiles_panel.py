from tkinter import ttk

from endohelper.ui.app_ui_profiles_spinner import CircleSpinner


class AppUIProfilesPanelMixin:
    def _build_profile_panel(self, root):
        # Mode/profile switch buttons.
        frm = ttk.LabelFrame(root, text="\u0420\u0435\u0436\u0438\u043c")
        frm.pack(fill="x", pady=6)

        self._profile_buttons = {}
        for idx, spec in enumerate(getattr(self, "_iter_profiles", lambda: [])()):
            btn = ttk.Button(
                frm,
                text=spec.button_label,
                command=lambda profile_id=spec.profile_id: self.switch_profile(profile_id),
            )
            padx_left = 10 if idx == 0 else 6
            btn.pack(side="left", padx=(padx_left, 0), pady=8)
            self._profile_buttons[spec.profile_id] = btn

        self.run_progress = CircleSpinner(frm)
        self.run_progress.pack(side="left", padx=(12, 0), pady=8)
        attach_tooltip = getattr(self, "_attach_tooltip", None)
        if callable(attach_tooltip):
            try:
                attach_tooltip(self.run_progress, "\u0418\u0434\u0451\u0442 \u0432\u044b\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u0435 \u043e\u043f\u0435\u0440\u0430\u0446\u0438\u0438.")
            except Exception:
                pass

class AppMenuHotkeysMixin:
    @staticmethod
    def _app_menu_module():
        from endohelper.ui import app_menu as app_menu_module

        return app_menu_module

    def _unbind_app_hotkeys(self):
        bindings = list(getattr(self, "_app_hotkey_bindings", []) or [])
        for sequence, bind_id in bindings:
            try:
                self.unbind(sequence, bind_id)
            except Exception:
                pass
        self._app_hotkey_bindings = []

    def _bind_app_hotkeys(self):
        module = self._app_menu_module()
        self._unbind_app_hotkeys()
        if not module.is_enabled("hotkeys"):
            return
        hotkeys_map = module.normalize_hotkeys_map(getattr(self, "hotkeys_map", {}))
        action_map = {
            module.HOTKEY_ACTION_GENERATE: getattr(self, "generate", None),
            module.HOTKEY_ACTION_PREVIEW: getattr(self, "preview", None),
            module.HOTKEY_ACTION_PRINT: getattr(self, "print_last", None),
            module.HOTKEY_ACTION_SHEET_SELECTOR: getattr(self, "open_sheet_selector", None),
            module.HOTKEY_ACTION_COLUMN_MAPPING: getattr(self, "open_column_mapping", None),
            module.HOTKEY_ACTION_OPEN_SETTINGS: getattr(self, "open_settings_hub", None),
            module.HOTKEY_ACTION_OPEN_EDITOR: getattr(self, "open_protocol_editor", None),
            module.HOTKEY_ACTION_OPEN_HELP: getattr(self, "open_help_manual", None),
            module.HOTKEY_ACTION_FOCUS_STUDY: getattr(self, "focus_study_no", None),
        }

        bound = []
        for action, callback in action_map.items():
            if not callable(callback):
                continue
            sequence = str(hotkeys_map.get(action, "") or "").strip()
            if not sequence:
                continue

            def _handler(_event, cb=callback):
                try:
                    cb()
                except Exception:
                    pass
                return "break"

            try:
                bind_id = self.bind(sequence, _handler, add="+")
            except Exception:
                continue
            if bind_id:
                bound.append((sequence, bind_id))

        self._app_hotkey_bindings = bound

class ProtocolEditorHotkeysMixin:
    @staticmethod
    def _protocol_editor_module():
        from endohelper.ui import protocol_editor as protocol_editor_module

        return protocol_editor_module

    def _hotkey_label(self, action: str) -> str:
        module = self._protocol_editor_module()
        sequence = str(self.hotkeys_map.get(action, "") or "")
        display = module.format_hotkey_for_ui(sequence)
        return display or sequence

    def _update_hotkeys_hint(self):
        module = self._protocol_editor_module()
        text = (
            f"{self._hotkey_label(module.HOTKEY_ACTION_SAVE_TAB)}: сохранить вкладку | "
            f"{self._hotkey_label(module.HOTKEY_ACTION_SAVE_ALL)}: сохранить всё | "
            f"{self._hotkey_label(module.HOTKEY_ACTION_REFRESH_HINTS)}: подсказки | "
            f"{self._hotkey_label(module.HOTKEY_ACTION_OPEN_SNAPSHOTS)}: снимки"
        )
        self._hotkeys_hint_var.set(text)

    def _unbind_hotkeys(self):
        bound = list(getattr(self, "_bound_hotkeys", []) or [])
        for sequence, bind_id in bound:
            try:
                self.unbind(sequence, bind_id)
            except Exception:
                pass
        self._bound_hotkeys = []

    def _bind_hotkeys(self):
        module = self._protocol_editor_module()
        self._unbind_hotkeys()
        action_map = {
            module.HOTKEY_ACTION_SAVE_TAB: self._save_current_tab,
            module.HOTKEY_ACTION_SAVE_ALL: self.save_all,
            module.HOTKEY_ACTION_REFRESH_HINTS: self.refresh_variable_hints,
            module.HOTKEY_ACTION_OPEN_SNAPSHOTS: self._open_snapshots_window,
        }

        bound = []
        for action, callback in action_map.items():
            sequence = str(self.hotkeys_map.get(action, "") or "").strip()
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

        self._bound_hotkeys = bound

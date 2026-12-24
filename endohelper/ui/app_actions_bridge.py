from endohelper.ui.app_menu_bridge import AppMenuBridgeMixin


class AppActionsBridgeMixin(AppMenuBridgeMixin):
    def _actions(self):
        return getattr(self, "actions_controller", None)

    def _call_actions(self, name: str, *args, **kwargs):
        actions = self._actions()
        if actions is None:
            return None
        callback = getattr(actions, name, None)
        if callable(callback):
            return callback(*args, **kwargs)
        return None

    def generate(self):
        return self._call_actions("generate")

    def generate_consent(self):
        return self._call_actions("generate_consent")

    def generate_batch(self, raw_study_numbers: str = "", max_items: int = 200):
        return self._call_actions(
            "generate_batch",
            raw_study_numbers=raw_study_numbers,
            max_items=max_items,
        )

    def preview(self):
        return self._call_actions("preview")

    def print_last(self):
        return self._call_actions("print_last")

    def open_protocol_editor(self):
        return self._call_actions("open_protocol_editor")

    def _resolve_study_table_context(self) -> dict:
        return self._call_actions("_resolve_study_table_context")

    def queue_study_lookup(self, delay_ms=None):
        return self._call_actions("queue_study_lookup", delay_ms=delay_ms)

    def _cancel_pending_study_lookup(self):
        return self._call_actions("_cancel_pending_study_lookup")

    def refresh_study_lookup(self, force: bool = False):
        return self._call_actions("refresh_study_lookup", force=force)

    def refresh_study_no_suggestions(self, limit: int = 12):
        return self._call_actions("refresh_study_no_suggestions", limit=limit)

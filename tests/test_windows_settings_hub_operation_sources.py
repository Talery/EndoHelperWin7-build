import unittest
from types import SimpleNamespace

from endohelper.ui.windows_settings_hub_state_operation_edit import (
    SettingsHubStateOperationEditMixin,
)


class _Var:
    def __init__(self, value=""):
        self._value = value

    def get(self):
        return self._value

    def set(self, value):
        self._value = value


class TestWindowsSettingsHubOperationSources(unittest.TestCase):
    def _build_hub(self, items):
        calls = []
        return SimpleNamespace(
            _operation_table_sources=list(items),
            _operation_default_table_source_id="",
            _search_hint_var=_Var(""),
            _stash_selected_operation_source=lambda: calls.append("stash"),
            _refresh_operation_sources_list=lambda: calls.append("refresh"),
            _select_operation_source=lambda index: calls.append(("select", index)),
            _on_values_changed=lambda: calls.append("changed"),
            _to_text=lambda value: str(value or "").strip(),
            _calls=calls,
        )

    def test_add_operation_source_only_updates_hint_for_fixed_three_slots(self):
        hub = self._build_hub(
            [
                {"id": "source_1", "title": "Источник 1"},
                {"id": "source_2", "title": "Источник 2"},
            ]
        )

        SettingsHubStateOperationEditMixin._add_operation_source(hub)

        self.assertEqual(len(hub._operation_table_sources), 2)
        self.assertEqual(
            hub._search_hint_var.get(),
            "Для режима операции используются только 3 таблицы.",
        )
        self.assertEqual(hub._calls, [])

    def test_add_operation_source_ignores_fourth_source(self):
        hub = self._build_hub(
            [
                {"id": "source_1", "title": "Источник 1"},
                {"id": "source_2", "title": "Источник 2"},
                {"id": "source_3", "title": "Источник 3"},
            ]
        )

        SettingsHubStateOperationEditMixin._add_operation_source(hub)

        self.assertEqual(len(hub._operation_table_sources), 3)
        self.assertEqual(
            hub._search_hint_var.get(),
            "Для режима операции используются только 3 таблицы.",
        )
        self.assertEqual(hub._calls, [])


if __name__ == "__main__":
    unittest.main()

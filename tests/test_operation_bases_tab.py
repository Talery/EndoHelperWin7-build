import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from endohelper.core.services.operation_service import OperationBase
from endohelper.ui.editors.operation_bases_tab import OperationBasesTab
from endohelper.ui.protocol_editor import ProtocolEditorWindow


class _Var:
    def __init__(self, value=""):
        self._value = value

    def get(self):
        return self._value

    def set(self, value):
        self._value = value


class _Listbox:
    def __init__(self):
        self.delete_calls = []
        self.insert_calls = []
        self.selection_set_calls = []
        self.activate_calls = []
        self.see_calls = []

    def delete(self, idx):
        self.delete_calls.append(idx)

    def insert(self, idx, value):
        self.insert_calls.append((idx, value))

    def selection_set(self, idx):
        self.selection_set_calls.append(idx)

    def activate(self, idx):
        self.activate_calls.append(idx)

    def see(self, idx):
        self.see_calls.append(idx)


class TestOperationBasesTab(unittest.TestCase):
    def _build_tab_state(self, *, current_title: str, edited_title: str):
        return SimpleNamespace(
            current_index=0,
            items=[
                OperationBase(
                    title=current_title,
                    table_source_id="gastro_main",
                    service_code="S1",
                    operation_name="N1",
                    main_disease="D1",
                    operation_description="Desc",
                    operation_course="Course",
                    medical_devices="Dev",
                )
            ],
            title_var=_Var(edited_title),
            table_source_id_var=_Var("gastro_main"),
            service_code_var=_Var("S1"),
            operation_name_var=_Var("N1"),
            main_disease_var=_Var("D1"),
            txt_operation_description=object(),
            txt_operation_course=object(),
            txt_medical_devices=object(),
            _get_text=lambda _widget: "same",
            _table_source_display_to_id={},
            _suspend_select=False,
            lst=_Listbox(),
        )

    def test_source_options_show_filename_but_save_only_binding(self):
        master = SimpleNamespace(
            _get_operation_table_sources=lambda: [
                {"id": "source_2", "title": "Файл 2", "excel_path": "data/journal.xlsx"},
            ],
            _get_operation_default_table_source_id=lambda: "source_2",
        )
        tab = self._build_tab_state(current_title="База", edited_title="База")
        tab.owner = SimpleNamespace(master=master)
        tab.owner.get_operation_table_source_options = lambda: (
            ProtocolEditorWindow.get_operation_table_source_options(tab.owner)
        )
        tab.cmb_table_source = Mock()
        OperationBasesTab._refresh_table_source_options(tab)
        self.assertIn("journal.xlsx", tab._table_source_id_to_display["source_2"])
        self.assertIn("Файл 2", tab._table_source_id_to_display[""])
        for binding in ("source_2", ""):
            tab.table_source_id_var.set(tab._table_source_id_to_display[binding])
            OperationBasesTab._stash_current_form(tab)
            self.assertEqual(tab.items[0].table_source_id, binding)

    def test_stash_current_form_does_not_touch_listbox_when_title_unchanged(self):
        tab = self._build_tab_state(current_title="Base A", edited_title="Base A")

        OperationBasesTab._stash_current_form(tab)

        self.assertEqual(tab.lst.delete_calls, [])
        self.assertEqual(tab.lst.insert_calls, [])
        self.assertEqual(tab.items[0].title, "Base A")

    def test_stash_current_form_updates_listbox_once_when_title_changed(self):
        tab = self._build_tab_state(current_title="Base A", edited_title="Base B")

        OperationBasesTab._stash_current_form(tab)

        self.assertEqual(tab.lst.delete_calls, [0])
        self.assertEqual(tab.lst.insert_calls, [(0, "Base B")])
        self.assertEqual(tab.lst.selection_set_calls, [0])
        self.assertEqual(tab.items[0].title, "Base B")
        self.assertFalse(tab._suspend_select)

    def test_on_select_is_ignored_while_selection_is_suspended(self):
        calls = []
        tab = SimpleNamespace(
            _suspend_select=True,
            _stash_current_form=lambda: calls.append("stash"),
            _selected_index=lambda: 0,
            _load_current_to_form=lambda: calls.append("load"),
            current_index=None,
        )

        OperationBasesTab.on_select(tab)

        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()

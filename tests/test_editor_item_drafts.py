import unittest

from endohelper.ui.editors.modules_tab import ModulesTab
from endohelper.ui.editors.templates_tab import TemplatesTab


class _Var:
    def __init__(self, value=None):
        self._value = value

    def get(self):
        return self._value

    def set(self, value):
        self._value = value


class _Entry:
    def __init__(self, value=""):
        self._value = str(value or "")

    def delete(self, *_args):
        self._value = ""

    def insert(self, *_args):
        value = _args[1] if len(_args) > 1 else ""
        self._value = str(value or "")

    def get(self):
        return self._value


class _Text:
    def __init__(self, value=""):
        self._value = str(value or "")

    def delete(self, *_args):
        self._value = ""

    def insert(self, *_args):
        value = _args[1] if len(_args) > 1 else ""
        self._value = str(value or "")

    def get(self, *_args):
        return self._value


class _Listbox:
    def __init__(self, items=None):
        self.items = list(items or [])
        self._selection = []
        self._active = None

    def _norm_index(self, index):
        if isinstance(index, str):
            if index == "end":
                return len(self.items) - 1
            return int(index)
        return int(index)

    def curselection(self):
        return tuple(self._selection)

    def selection_set(self, index):
        idx = self._norm_index(index)
        if idx < 0 or idx >= len(self.items):
            self._selection = []
            return
        self._selection = [idx]

    def selection_clear(self, *_args):
        self._selection = []

    def activate(self, index):
        self._active = self._norm_index(index)

    def see(self, _index):
        return None

    def delete(self, *args):
        if len(args) == 2 and args[0] == 0 and args[1] == "end":
            self.items = []
            self._selection = []
            return
        if len(args) == 1:
            idx = self._norm_index(args[0])
            if 0 <= idx < len(self.items):
                self.items.pop(idx)
                if self._selection == [idx]:
                    self._selection = []

    def insert(self, index, value):
        if index == "end":
            self.items.append(value)
            return
        idx = self._norm_index(index)
        if idx < 0:
            idx = 0
        if idx > len(self.items):
            idx = len(self.items)
        self.items.insert(idx, value)

    def size(self):
        return len(self.items)

    def get(self, index):
        return self.items[int(index)]


class _Owner:
    def mark_dirty(self, *_args):
        return None

    def _set_status(self, *_args, **_kwargs):
        return None

    def schedule_preview_refresh(self, *_args, **_kwargs):
        return None


class _OwnerWithCounters(_Owner):
    def __init__(self):
        self.statuses = []
        self.preview_refresh_calls = 0
        self.dirty_calls = 0

    def mark_dirty(self, *_args):
        self.dirty_calls += 1

    def _set_status(self, message, ok=True):
        self.statuses.append((str(message), bool(ok)))

    def schedule_preview_refresh(self, *_args, **_kwargs):
        self.preview_refresh_calls += 1


class TestTemplatesDrafts(unittest.TestCase):
    def test_switching_items_preserves_unsaved_fields(self):
        tab = TemplatesTab.__new__(TemplatesTab)
        tab.owner = _Owner()
        tab.tpl_items_order = ["A", "B"]
        tab.tpl_variants = {"A": "Body A", "B": "Body B"}
        tab.conclusion_aliases_by_section = {}
        tab._draft_title_by_key = {}
        tab.current_key = "A"
        tab.lst = _Listbox(tab.tpl_items_order)
        tab.ent_title = _Entry("Черновик A")
        tab.txt_body = _Text("Текст черновика A")
        tab.include_in_conclusion_var = _Var(False)
        tab._selected_section = lambda: "stomach"

        tab.lst.selection_set(1)
        TemplatesTab.on_select(tab)
        self.assertEqual(tab.current_key, "B")

        tab.lst.selection_set(0)
        TemplatesTab.on_select(tab)
        self.assertEqual(tab.current_key, "A")
        self.assertEqual(tab.ent_title.get(), "Черновик A")
        self.assertEqual(tab.txt_body.get("1.0", "end"), "Текст черновика A")


class TestModulesDrafts(unittest.TestCase):
    def test_switching_items_preserves_unsaved_module_form(self):
        tab = ModulesTab.__new__(ModulesTab)
        tab.owner = _Owner()
        tab.mod_items_order = ["M1", "M2"]
        tab.mod_data = {
            "modules": {
                "M1": {"conclusion": "C1", "patches": [{"op": "append_field", "field": "X", "value": "v1"}]},
                "M2": {"conclusion": "C2", "patches": [{"op": "append_field", "field": "Y", "value": "v2"}]},
            }
        }
        tab.current_key = "M1"
        tab._draft_by_key = {}
        tab.available_vars = ["X", "Y"]
        tab.lst = _Listbox(tab.mod_items_order)
        tab.lst_patches = _Listbox([])
        tab.ent_name = _Entry("Черновик M1")
        tab.ent_concl = _Entry("Заключение M1 (черновик)")
        tab.op_var = _Var("append_field")
        tab.field_var = _Var("X")
        tab.txt_value = _Text("Значение M1 (черновик)")
        tab.patches = [{"op": "append_field", "field": "X", "value": "v1"}]
        tab.current_patch_index = 0
        tab._suspend_patch_select = False
        tab._suspend_patch_update = False

        tab.lst.selection_set(1)
        ModulesTab.on_select(tab)
        self.assertEqual(tab.current_key, "M2")

        tab.lst.selection_set(0)
        ModulesTab.on_select(tab)
        self.assertEqual(tab.current_key, "M1")
        self.assertEqual(tab.ent_name.get(), "Черновик M1")
        self.assertEqual(tab.ent_concl.get(), "Заключение M1 (черновик)")
        self.assertEqual(tab.txt_value.get("1.0", "end"), "Значение M1 (черновик)")

    def test_delete_last_module_allows_empty_section(self):
        owner = _OwnerWithCounters()
        tab = ModulesTab.__new__(ModulesTab)
        tab.owner = owner
        tab.mod_items_order = ["Solo"]
        tab.mod_data = {
            "modules": {
                "Solo": {"conclusion": "", "patches": [{"op": "append_field", "field": "X", "value": "v"}]},
            }
        }
        tab.current_key = "Solo"
        tab._draft_by_key = {"Solo": {"name": "Solo"}}
        tab.lst = _Listbox(tab.mod_items_order)
        tab.lst.selection_set(0)
        tab._form_cleared = False
        tab._clear_form = lambda: setattr(tab, "_form_cleared", True)

        ModulesTab.delete_module(tab)

        self.assertEqual(tab.mod_items_order, [])
        self.assertEqual(tab.mod_data.get("modules"), {})
        self.assertIsNone(tab.current_key)
        self.assertTrue(tab._form_cleared)
        self.assertEqual(owner.preview_refresh_calls, 1)
        self.assertEqual(owner.dirty_calls, 1)
        self.assertTrue(any("Удалён модуль: Solo" in msg for msg, ok in owner.statuses if ok))

    def test_move_module_up_updates_order(self):
        owner = _OwnerWithCounters()
        tab = ModulesTab.__new__(ModulesTab)
        tab.owner = owner
        tab.mod_items_order = ["M1", "M2", "M3"]
        tab.mod_data = {
            "modules": {
                "M1": {"conclusion": "", "patches": []},
                "M2": {"conclusion": "", "patches": []},
                "M3": {"conclusion": "", "patches": []},
            }
        }
        tab.current_key = "M2"
        tab.lst = _Listbox(tab.mod_items_order)
        tab.lst.selection_set(1)
        tab.on_select = lambda: setattr(tab, "current_key", tab._selected_key())

        ModulesTab.move_module_up(tab)

        self.assertEqual(tab.mod_items_order, ["M2", "M1", "M3"])
        self.assertEqual(list(tab.mod_data.get("modules", {}).keys()), ["M2", "M1", "M3"])
        self.assertEqual(tab.current_key, "M2")
        self.assertEqual(owner.dirty_calls, 1)
        self.assertTrue(any("Порядок модулей обновлён: M2" in msg for msg, ok in owner.statuses if ok))


if __name__ == "__main__":
    unittest.main()

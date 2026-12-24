import unittest

from endohelper.ui.editors.tab_common import (
    index_for_key,
    resolve_existing_path,
    resolve_file_options,
    select_list_index,
    selected_list_key,
    selected_option_filename,
    selected_option_label,
    sync_listbox,
)


class _Listbox:
    def __init__(self, items=None):
        self.items = list(items or [])
        self._selection = []
        self._active = None

    def curselection(self):
        return tuple(self._selection)

    def selection_clear(self, *_args):
        self._selection = []

    def selection_set(self, index):
        idx = int(index)
        if 0 <= idx < len(self.items):
            self._selection = [idx]

    def activate(self, index):
        self._active = int(index)

    def see(self, _index):
        return None

    def delete(self, start, end=None):
        if start == 0 and end == "end":
            self.items = []
            self._selection = []
            return
        if end is None:
            self.items.pop(int(start))

    def insert(self, index, value):
        if index == "end":
            self.items.append(value)
            return
        self.items.insert(int(index), value)


class TestTabCommon(unittest.TestCase):
    def test_resolve_file_options_and_selected_option_helpers(self):
        raw = [("Section A", "a.json"), ("", "bad.json"), None]
        options = resolve_file_options(raw, ("fallback.json",))

        self.assertEqual(options, [("Section A", "a.json")])
        self.assertEqual(selected_option_filename("Section A", options, "x.json"), "a.json")
        self.assertEqual(selected_option_filename("", options, "x.json"), "x.json")
        self.assertEqual(selected_option_label("a.json", options), "Section A")

    def test_resolve_existing_path_uses_legacy_fallback(self):
        existing = {"C:/repo/legacy.json"}
        path, source = resolve_existing_path(
            "modern.json",
            path_resolver=lambda name: f"C:/repo/{name}",
            resolve_section=lambda name: "sec" if name == "modern.json" else "",
            legacy_name_for_section=lambda section: "legacy.json" if section == "sec" else "",
            path_exists=lambda candidate: candidate in existing,
        )

        self.assertEqual(path, "C:/repo/legacy.json")
        self.assertEqual(source, "legacy.json")

    def test_list_helpers_keep_current_key_and_sync(self):
        listbox = _Listbox(["A", "B"])

        self.assertEqual(selected_list_key(listbox, ["A", "B"], "B"), "B")
        self.assertEqual(index_for_key(["A", "B"], "B"), 1)

        select_list_index(listbox, ["A", "B"], 0)
        self.assertEqual(listbox.curselection(), (0,))

        sync_listbox(listbox, ["X", "Y", "Z"])
        self.assertEqual(listbox.items, ["X", "Y", "Z"])


if __name__ == "__main__":
    unittest.main()

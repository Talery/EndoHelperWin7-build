import unittest

from endohelper.ui.editors.replacements_tab_actions import add_or_update_replacement


class _Entry:
    def __init__(self, value: str):
        self._value = value

    def get(self):
        return self._value


class _Tree:
    def __init__(self):
        self._items = {}
        self._next_id = 0

    def get_children(self):
        return list(self._items.keys())

    def item(self, iid, option=None, **kwargs):
        if kwargs:
            self._items[iid] = tuple(kwargs.get("values") or ())
            return None
        values = self._items.get(iid, ())
        if option == "values":
            return values
        return {"values": values}

    def insert(self, _parent, _index, values=()):
        self._next_id += 1
        iid = f"item-{self._next_id}"
        self._items[iid] = tuple(values or ())
        return iid


class _Owner:
    def __init__(self):
        self.dirty = []
        self.statuses = []

    def mark_dirty(self, tab_id):
        self.dirty.append(tab_id)

    def _set_status(self, text, ok):
        self.statuses.append((text, ok))


class _Tab:
    TAB_ID = "replacements"

    def __init__(self):
        self.owner = _Owner()
        self.save_calls = 0

    def save_file(self):
        self.save_calls += 1


class TestReplacementsTabActions(unittest.TestCase):
    def setUp(self):
        self.ui = {
            "excel_empty": "{label}: empty",
            "updated": "{label}: {src}->{dst}",
            "added": "{label}: {src}->{dst}",
        }

    def test_add_or_update_replacement_saves_immediately_on_add(self):
        tab = _Tab()
        tree = _Tree()

        add_or_update_replacement(
            tab,
            "Устройства",
            tree,
            _Entry("A"),
            _Entry("B"),
            ui=self.ui,
        )

        self.assertEqual(tab.save_calls, 1)
        self.assertEqual(list(tree._items.values()), [("A", "B")])

    def test_add_or_update_replacement_saves_immediately_on_update(self):
        tab = _Tab()
        tree = _Tree()
        tree.insert("", "end", values=("A", "old"))

        add_or_update_replacement(
            tab,
            "Устройства",
            tree,
            _Entry("A"),
            _Entry("new"),
            ui=self.ui,
        )

        self.assertEqual(tab.save_calls, 1)
        self.assertEqual(list(tree._items.values()), [("A", "new")])


if __name__ == "__main__":
    unittest.main()

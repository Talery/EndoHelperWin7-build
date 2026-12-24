import json
import tempfile
import unittest
from types import SimpleNamespace

from endohelper.ui.editors.defaults_tab_state import save_defaults_file
from endohelper.ui.editors.defaults_tab_texts import UI_DEFAULTS_TAB


class _OwnerStub:
    def __init__(self, base_dir: str):
        self._base_dir = base_dir
        self.cleared = []
        self.statuses = []

    def _path(self, filename: str) -> str:
        import os

        return os.path.join(self._base_dir, filename)

    def clear_dirty(self, tab_id: str) -> None:
        self.cleared.append(tab_id)

    def _set_status(self, message: str, ok: bool = True) -> None:
        self.statuses.append((message, ok))


class TestDefaultsTabState(unittest.TestCase):
    def test_save_defaults_file_preserves_reserved_base_default_metadata_from_disk(self):
        with tempfile.TemporaryDirectory() as tmp:
            owner = _OwnerStub(tmp)
            path = owner._path("defaults.json")
            initial_payload = {
                "stomach": {"CONTENT": "base"},
                "__base_default__": {"stomach": "Новая база"},
            }
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(initial_payload, handle, ensure_ascii=False, indent=2)

            tab = SimpleNamespace(
                owner=owner,
                data={
                    "stomach": {"CONTENT": "updated"},
                    "__base_default__": {"stomach": "Старая база"},
                },
            )

            save_defaults_file(tab, tab_id="Defaults", ui=UI_DEFAULTS_TAB)

            with open(path, "r", encoding="utf-8") as handle:
                saved = json.load(handle)

            self.assertEqual(saved["stomach"], {"CONTENT": "updated"})
            self.assertEqual(saved["__base_default__"], {"stomach": "Новая база"})
            self.assertEqual(owner.cleared, ["Defaults"])
            self.assertTrue(owner.statuses)
            self.assertTrue(owner.statuses[-1][1])


if __name__ == "__main__":
    unittest.main()

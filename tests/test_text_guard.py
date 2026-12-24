import unittest

from endohelper.ui.editors.defaults_tab import DefaultsTab
from endohelper.ui.editors.text_guard import looks_mojibake, safe_ui_text


class _OwnerStub:
    def __init__(self, options):
        self._options = options

    def get_defaults_section_options(self):
        return list(self._options)


class TestTextGuard(unittest.TestCase):
    def test_looks_mojibake_detects_broken_sequence(self):
        broken = "\u0420\u0420\u00b5\u0421\u0455\u0420\u00b5\u0420\u00b7\u0420\u0420"
        self.assertTrue(looks_mojibake(broken))

    def test_safe_ui_text_uses_fallback_for_broken_sequence(self):
        broken = "\u0420\u0420\u00b5\u0421\u0455\u0420\u00b5\u0420\u00b7\u0420\u0420"
        fallback = "\u041f\u0435\u0440\u0435\u0437\u0430\u0433\u0440\u0443\u0437\u0438\u0442\u044c"
        self.assertEqual(safe_ui_text(broken, fallback), fallback)

    def test_defaults_section_options_recovers_broken_label(self):
        tab = DefaultsTab.__new__(DefaultsTab)
        tab.owner = _OwnerStub(
            options=[
                ("\u0420\u0420\u00b5\u0421\u0455\u0420\u00b5\u0420\u00b7\u0420\u0420", "stomach"),
            ]
        )
        options = DefaultsTab._resolve_section_options(tab)
        self.assertEqual(options, [("\u0416\u0435\u043b\u0443\u0434\u043e\u043a", "stomach")])


if __name__ == "__main__":
    unittest.main()


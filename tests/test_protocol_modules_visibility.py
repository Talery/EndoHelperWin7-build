import unittest

from endohelper.ui.protocol_modules_editor import ProtocolModulesEditorMixin


class _FakeWidget:
    def __init__(self, *, visible=True):
        self.visible = bool(visible)
        self.pack_calls = []
        self.forget_calls = 0
        self._pack_before = object()

    def winfo_manager(self):
        return "pack" if self.visible else ""

    def pack(self, **kwargs):
        self.visible = True
        self.pack_calls.append(dict(kwargs))

    def pack_forget(self):
        self.visible = False
        self.forget_calls += 1


class _Dummy(ProtocolModulesEditorMixin):
    pass


class TestProtocolModulesVisibility(unittest.TestCase):
    def test_visibility_toggles_per_section(self):
        dummy = _Dummy()
        dummy.sec_esophagus_modules = _FakeWidget(visible=True)
        dummy.sec_stomach_modules = _FakeWidget(visible=True)
        dummy.sec_duodenum_modules = _FakeWidget(visible=True)

        dummy._set_modules_block_visibility("stomach", False)

        self.assertTrue(dummy.sec_esophagus_modules.visible)
        self.assertFalse(dummy.sec_stomach_modules.visible)
        self.assertTrue(dummy.sec_duodenum_modules.visible)
        self.assertEqual(dummy.sec_stomach_modules.forget_calls, 1)

    def test_show_restores_pack_params(self):
        dummy = _Dummy()
        dummy.sec_esophagus_modules = _FakeWidget(visible=False)
        dummy.sec_stomach_modules = _FakeWidget(visible=True)
        dummy.sec_duodenum_modules = _FakeWidget(visible=True)

        dummy._set_modules_block_visibility("esophagus", True)

        self.assertTrue(dummy.sec_esophagus_modules.visible)
        self.assertEqual(len(dummy.sec_esophagus_modules.pack_calls), 1)
        call = dummy.sec_esophagus_modules.pack_calls[0]
        self.assertEqual(call.get("fill"), "x")
        self.assertEqual(call.get("padx"), 6)
        self.assertEqual(call.get("pady"), (0, 6))
        self.assertIs(call.get("before"), dummy.sec_esophagus_modules._pack_before)


if __name__ == "__main__":
    unittest.main()

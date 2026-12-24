import unittest

from endohelper.ui.placeholder_reference import build_placeholder_reference_text


class TestPlaceholderReference(unittest.TestCase):
    def test_build_placeholder_reference_text_contains_common_document_fields(self):
        text = build_placeholder_reference_text()

        self.assertIn("{{FieldName}}", text)
        self.assertIn("[[FieldName]]", text)
        self.assertIn("PatientName", text)
        self.assertIn("Адрес пациента", text)
        self.assertIn("PatientAddress", text)
        self.assertIn("Address", text)
        self.assertIn("ConclusionText", text)
        self.assertIn("OperationProtocolNum", text)

    def test_build_placeholder_reference_text_contains_profile_aliases_and_module_placeholders(self):
        text = build_placeholder_reference_text()

        self.assertIn("RectumText", text)
        self.assertIn("BronchiText", text)
        self.assertIn("[cm], [cm1], [cm2]", text)
        self.assertIn("{txt1}", text)


if __name__ == "__main__":
    unittest.main()

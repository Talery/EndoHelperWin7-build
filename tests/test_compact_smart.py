import unittest
from endohelper.core.smart_protocol import check_text, erosion_text, numeric_cm


class SmartRulesTest(unittest.TestCase):
    def test_normal_and_negation(self):
        for text in ("Просвет не изменён. Слизистая розовая.", "Эрозий нет.",
                     "Эрозии не выявлены.", "Без эрозий.", "Размер 0,4 см."):
            self.assertFalse(check_text({"stomach": text}, ""), text)

    def test_duplicate_and_empty(self):
        issues = check_text({"stomach": "Складки обычные. Складки обычные. До [cm] см."}, "{{Test}}")
        self.assertEqual([i.code for i in issues].count("duplicate"), 1)
        self.assertEqual([i.code for i in issues].count("field"), 2)
        self.assertTrue(any(i.code == "size" for i in check_text({"a": "Размером до см."}, "")))

    def test_conflict(self):
        issues = check_text({"stomach": "Слизистая без изменений. Множественные эрозии."}, "")
        self.assertEqual({i.code for i in issues}, {"mismatch", "conflict"})
        self.assertFalse(check_text({"stomach": "Эрозии до 0,2 см."}, "Эрозивная гастропатия."))
        self.assertFalse(check_text({"stomach": "Просвет не изменён. Слизистая розовая.",
                                     "duodenum": "Эрозии до 0,2 см."}, "Эрозивная дуоденопатия."))

    def test_form(self):
        self.assertEqual(numeric_cm(" 0.4 "), "0,4")
        for invalid in ("", "0", "0.00", "-1", "1,5 см", "1e2", "[cm]"):
            self.assertIsNone(numeric_cm(invalid))
        values = dict(site="В теле желудка", count="Одна", cm="0,4", shape="округлой формы", bed="")
        self.assertEqual(erosion_text(values), "В теле желудка одна эрозия округлой формы размером до 0,4 см.")
        values.update(count="Множественные", bed="с фибрином на дне")
        self.assertIn("множественные эрозии округлой формы размером до 0,4 см, с фибрином на дне", erosion_text(values))


class LegacyCleanupTest(unittest.TestCase):
    def test_only_this_installation_and_known_files(self):
        import hashlib
        import os
        import tempfile
        from pathlib import Path
        from endohelper.core.compact_drafts import clear_legacy_patient_data

        with tempfile.TemporaryDirectory() as root:
            app = Path(root)
            digest = hashlib.sha256(os.path.normcase(root).encode()).hexdigest()[:16]
            drafts = app / "EndoHelper" / "compact-drafts" / digest
            drafts.mkdir(parents=True)
            files = [drafts / ("a" * 64 + ".ehdraft"), drafts / "tmp12_45678.tmp"]
            other = drafts.parent / "other" / files[0].name
            other.parent.mkdir()
            keep = [other, drafts / "other.tmp", drafts / "custom.ehdraft", app / "report.docx"]
            for path in files + keep:
                path.write_bytes(b"synthetic")
            settings = [app / "profiles" / "gastroscopy" / "settings.json", app / "settings_colonoscopy.json"]
            settings[0].parent.mkdir(parents=True)
            for path in settings:
                path.write_text('{"last_study_no":"test","other":1}')
            for _ in range(2):
                self.assertTrue(clear_legacy_patient_data(root, root))
            self.assertFalse(any(path.exists() for path in files))
            self.assertTrue(all(path.read_bytes() == b"synthetic" for path in keep))
            for path in settings:
                self.assertNotIn("last_study_no", path.read_text())
                self.assertIn("other", path.read_text())

    def test_unreadable_settings_are_not_overwritten(self):
        import tempfile
        from pathlib import Path
        from endohelper.core.compact_drafts import clear_legacy_patient_data

        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "settings.json"
            path.write_bytes(b"{broken")
            self.assertFalse(clear_legacy_patient_data(root, root))
            self.assertEqual(path.read_bytes(), b"{broken")

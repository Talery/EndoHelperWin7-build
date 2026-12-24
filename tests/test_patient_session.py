import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from endohelper.ui.draft_session import DraftSession


class PatientSessionTest(unittest.TestCase):
    def setUp(self):
        self.ui = Mock()
        app = self.ui.app
        app._is_operation_mode.return_value = False
        app.study_no_var.get.return_value = "111"
        app.excel_path_var.get.return_value = "test.xlsx"
        app.sheet_name_var.get.return_value = "Test"
        app.use_active_sheet_var.get.return_value = False
        app.profile_var.get.return_value = "gastroscopy"

    def test_no_disk_no_delayed_save_or_recovery(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, LOCALAPPDATA=root):
            session = DraftSession(self.ui)
            session.start()
            session.found("test.xlsx", "111", "Test", False, "Учебный А", "01.01.1990")
            session.changed()
            self.assertFalse(session.mismatch())
            session.pause()
            self.assertIsNone(session.identity())
            self.assertIsNone(session.owner)
            self.ui.app.after.assert_not_called()
            self.ui.app.after_idle.assert_not_called()
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_operation_journal_change_before_lookup_marks_edited_text(self):
        app = self.ui.app
        app._is_operation_mode.return_value = True
        table = {"excel_path": "one.xlsx", "sheet_name": "Лист", "use_active_sheet": False}
        app._resolve_study_table_context.return_value = table
        session = DraftSession(self.ui)
        session.start()
        session.changed()
        table["excel_path"] = "two.xlsx"
        session.source_changed()
        self.assertTrue(session.mismatch())
        app._resolve_study_table_context.side_effect = ValueError("Нет таблицы")
        self.assertTrue(session.mismatch())

    def test_same_number_changed_patient_and_reset(self):
        session = DraftSession(self.ui)
        session.start()
        session.changed()
        session.found("test.xlsx", "111", "Test", False, "Учебный А", "01.01.1990")
        self.assertFalse(session.mismatch())
        session.source_changed()
        session.found("test.xlsx", "111", "Test", False, "Учебный А", "02.02.1991")
        self.assertTrue(session.mismatch())
        session.start()
        self.assertFalse(session.mismatch())
        session.changed()
        self.ui.app.study_no_var.get.return_value = "222"
        session.source_changed()
        self.assertTrue(session.mismatch())
        self.ui.app.study_no_var.get.return_value = "111"
        session.source_changed()
        session.found("test.xlsx", "111", "Test", False, "Учебный А", "02.02.1991")
        self.assertFalse(session.mismatch())

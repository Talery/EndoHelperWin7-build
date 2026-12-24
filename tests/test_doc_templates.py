import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from endohelper.ui.app_state import AppStateMixin
from endohelper.core.services.doc_templates import template_initial_dir


class TestDocTemplates(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.doc = self.root / "doc"
        self.doc.mkdir()

    def load(self, profile="gastroscopy", **settings):
        with patch.object(sys, "frozen", True, create=True), \
                patch.object(sys, "executable", str(self.root / "EndoHelper.exe")), \
                patch("endohelper.ui.app_state.load_settings", return_value=settings):
            return AppStateMixin()._load_profile_settings(profile)

    def test_selects_profile_and_consent_from_executable_directory(self):
        for name in ("гастроскопия.docm", "Гастроскопия.DOCX", "колоноскопия.odt",
                     "бронхоскопия.doc", "операция.docx", "шаблоноперация.docx",
                     "согласие.docx", "Согласие_бронхоскопия.dotx"):
            (self.doc / name).touch()
        for profile, name in (("gastroscopy", "Гастроскопия.DOCX"),
                              ("colonoscopy", "колоноскопия.odt"),
                              ("bronchoscopy", "бронхоскопия.doc"),
                              ("operation", "шаблоноперация.docx")):
            with self.subTest(profile=profile):
                values = self.load(profile, excel_path="custom.xlsx")
                self.assertEqual(values["template_path"], str(self.doc / name))
                consent = "Согласие_бронхоскопия.dotx" if profile == "bronchoscopy" else "согласие.docx"
                self.assertEqual(values["consent_template_path"], str(self.doc / consent))
                self.assertEqual(values["excel_path"], "custom.xlsx")

    def test_existing_paths_win_then_same_filename_after_move(self):
        (self.doc / "гастроскопия.docx").touch()
        custom = self.root / "мой протокол.docx"
        custom.touch()
        settings = dict(template_path=str(custom), consent_template_path=r"D:\old\doc\спец.odt")
        (self.doc / "спец.odt").touch()
        self.assertEqual(self.load(**settings)["template_path"], str(custom))
        relocated = custom.rename(self.doc / custom.name)
        loaded = self.load(**settings)
        self.assertEqual(loaded["template_path"], str(relocated))
        self.assertEqual(loaded["consent_template_path"], str(self.doc / "спец.odt"))

    def test_unrelated_files_and_missing_folder_do_not_change_settings(self):
        for name in ("~$гастроскопия.docx", "гастроскопия.xlsx", "ворд.docx", "операция.docx"):
            (self.doc / name).touch()
        (self.doc / "гастроскопия.docx").mkdir()
        settings = {"template_path": "old.docx"}
        self.assertEqual(self.load(**settings), settings)
        self.doc.rename(self.root / "elsewhere")
        self.assertEqual(self.load(**settings), settings)

    def test_relative_doc_path_is_resolved_against_executable(self):
        custom = self.doc / "мой.docx"
        custom.touch()
        self.assertEqual(self.load(template_path=os.path.join("doc", custom.name))["template_path"],
                         str(custom))

    def test_settings_dialog_starts_in_doc_for_an_unknown_name(self):
        self.assertEqual(template_initial_dir(str(self.root), ""), str(self.doc))
        custom = self.root / "outside.dotx"
        custom.touch()
        self.assertEqual(template_initial_dir(str(self.root), str(custom)), str(self.root))

import unittest

from unittest import mock

from endohelper.core.services.menu_service import (
    build_column_mapping_dialog_data,
    build_current_paths_log_lines,
    build_settings_payload,
    ensure_existing_dir,
    format_base_section_state_message,
    format_shorten_logs_state_message,
    normalize_picked_path,
    resolve_dialog_initial_dir,
    resolve_column_mapping_save,
)


class TestMenuService(unittest.TestCase):
    def test_dialog_path_helpers(self):
        is_dir = lambda p: p in {r"D:\ok", r"D:\fallback"}
        self.assertEqual(
            resolve_dialog_initial_dir(r"D:\ok", r"D:\fallback", is_dir),
            r"D:\ok",
        )
        self.assertEqual(
            resolve_dialog_initial_dir(r"D:\missing", r"D:\fallback", is_dir),
            r"D:\fallback",
        )
        self.assertEqual(
            normalize_picked_path(r" D:\x ", lambda s: s.strip()),
            r"D:\x",
        )
        self.assertEqual(normalize_picked_path("", lambda s: s), "")

        self.assertEqual(
            ensure_existing_dir(r"D:\ok", is_dir, "error"),
            r"D:\ok",
        )
        with self.assertRaisesRegex(ValueError, "error"):
            ensure_existing_dir(r"D:\bad", is_dir, "error")

    def test_normalize_picked_path_does_not_call_normalizer_for_blank(self):
        normalize = mock.Mock(side_effect=RuntimeError("must not be called"))
        self.assertEqual(normalize_picked_path("   ", normalize), "")
        normalize.assert_not_called()

    def test_build_settings_payload(self):
        payload = build_settings_payload(
            excel_path=r" D:\data.xlsx ",
            template_path=r"D:\template.docx",
            consent_template_path=r"D:\consent.docx",
            texts_dir=r"D:\protocol_texts",
            default_save_dir=r"D:\out",
            window_geometry=" 1200x800+40+30 ",
            study_no=" 42 ",
            ignore_empty=True,
            auto_conclusion=False,
            conclusion_dragdrop_enabled=True,
            shorten_fio_in_logs=True,
            show_base_esophagus=False,
            show_base_stomach=True,
            show_base_duodenum=False,
            sheet_name=" Лист1 ",
            use_active_sheet=True,
            conclusion_item_priority={"атрофия": "2", "гастрит.": 0, "bad": -1},
            column_mapping={"study_no": "№ исследования"},
            column_start_cells={"study_no": "A5"},
            hotkeys_map={"save_tab": "Ctrl+Q", "save_all": "Ctrl+Shift+S", "generate": "F9"},
            normalize_path=lambda v: (v or "").strip(),
        )

        self.assertEqual(payload["excel_path"], r"D:\data.xlsx")
        self.assertEqual(payload["template_path"], r"D:\template.docx")
        self.assertEqual(payload["consent_template_path"], r"D:\consent.docx")
        self.assertEqual(payload["window_geometry"], "1200x800+40+30")
        self.assertNotIn("last_study_no", payload)
        self.assertFalse(payload["auto_conclusion"])
        self.assertTrue(payload["conclusion_dragdrop_enabled"])
        self.assertTrue(payload["use_active_sheet"])
        self.assertEqual(payload["sheet_name"], "Лист1")
        self.assertEqual(payload["conclusion_item_priority"], {"атрофия": 2, "гастрит": 0})
        self.assertEqual(payload["column_mapping"], {"study_no": "№ исследования"})
        self.assertEqual(payload["column_start_cells"], {"study_no": "A5"})
        self.assertIn("save_tab", payload["hotkeys_map"])
        self.assertIn("generate", payload["hotkeys_map"])

    def test_build_settings_payload_non_dict_mapping_defaults_to_empty(self):
        payload = build_settings_payload(
            excel_path="",
            template_path="",
            consent_template_path="",
            texts_dir="",
            default_save_dir="",
            study_no="",
            ignore_empty=False,
            auto_conclusion=False,
            conclusion_dragdrop_enabled=False,
            shorten_fio_in_logs=False,
            show_base_esophagus=False,
            show_base_stomach=False,
            show_base_duodenum=False,
            sheet_name="",
            use_active_sheet=False,
            conclusion_item_priority=None,
            column_mapping=None,
            column_start_cells=None,
            hotkeys_map=None,
            normalize_path=lambda v: v,
        )

        self.assertFalse(payload["conclusion_dragdrop_enabled"])
        self.assertEqual(payload["window_geometry"], "")
        self.assertEqual(payload["conclusion_item_priority"], {})
        self.assertEqual(payload["column_mapping"], {})
        self.assertEqual(payload["column_start_cells"], {})

    def test_build_column_mapping_dialog_data_without_table(self):
        data = build_column_mapping_dialog_data(
            table_path="",
            sheet_name="Лист1",
            use_active_sheet=False,
            current_mapping={"study_no": "№ исследования"},
            current_cells={"study_no": "A5"},
            path_exists=lambda _path: False,
            get_table_headers=lambda *_args: ["A", "B"],
        )

        self.assertEqual(data.headers, [])
        self.assertEqual(data.current_mapping, {"study_no": "№ исследования"})
        self.assertEqual(data.current_cells, {"study_no": "A5"})
        self.assertTrue(data.info_message)
        self.assertIn("вручную", data.info_message)

    def test_build_column_mapping_dialog_data_reads_headers(self):
        calls = []

        def fake_get_headers(path, sheet, use_active):
            calls.append((path, sheet, use_active))
            return [" № исследования ", "Пациент", "", None]

        data = build_column_mapping_dialog_data(
            table_path=r"D:\data.xlsx",
            sheet_name=" Лист1 ",
            use_active_sheet=True,
            current_mapping=None,
            current_cells=None,
            path_exists=lambda _path: True,
            get_table_headers=fake_get_headers,
        )

        self.assertEqual(calls, [(r"D:\data.xlsx", "Лист1", True)])
        self.assertEqual(data.headers, ["№ исследования", "Пациент"])
        self.assertEqual(data.current_mapping, {})
        self.assertEqual(data.current_cells, {})
        self.assertIsNone(data.info_message)

    def test_build_column_mapping_dialog_data_passes_none_sheet_for_blank_sheet_name(self):
        calls = []

        def fake_get_headers(path, sheet, use_active):
            calls.append((path, sheet, use_active))
            return []

        build_column_mapping_dialog_data(
            table_path=r"D:\data.xlsx",
            sheet_name="   ",
            use_active_sheet=False,
            current_mapping=None,
            current_cells=None,
            path_exists=lambda _path: True,
            get_table_headers=fake_get_headers,
        )

        self.assertEqual(calls, [(r"D:\data.xlsx", None, False)])

    def test_format_toggle_messages(self):
        self.assertIn("включено", format_shorten_logs_state_message(True))
        self.assertIn("Желудок", format_base_section_state_message("stomach", False))
        self.assertIn("скрыта", format_base_section_state_message("stomach", False))
        self.assertIn("custom", format_base_section_state_message("custom", True))
        self.assertIn(
            "Ободочная кишка",
            format_base_section_state_message(
                "stomach",
                True,
                section_titles={"stomach": "Ободочная кишка"},
            ),
        )

    def test_build_current_paths_log_lines(self):
        lines = build_current_paths_log_lines(
            excel_path="",
            template_path=r"D:\template.docx",
            consent_template_path=r"D:\consent.docx",
            sheet_name="",
            use_active_sheet=False,
            texts_dir="",
            default_save_dir=r"D:\out",
            shorten_fio_in_logs=True,
            show_base_esophagus=True,
            show_base_stomach=False,
            show_base_duodenum=True,
        )

        self.assertEqual(len(lines), 9)
        self.assertIn(r"D:\template.docx", lines[1])
        self.assertIn(r"D:\consent.docx", lines[2])
        self.assertIn(r"D:\out", lines[6])
        self.assertIn("да", lines[7])
        self.assertIn("Пищевод=да", lines[8])

        lines_profile = build_current_paths_log_lines(
            excel_path="",
            template_path=r"D:\template.docx",
            consent_template_path="",
            sheet_name="",
            use_active_sheet=False,
            texts_dir="",
            default_save_dir=r"D:\out",
            shorten_fio_in_logs=True,
            show_base_esophagus=True,
            show_base_stomach=False,
            show_base_duodenum=True,
            section_titles={
                "esophagus": "Прямая кишка",
                "stomach": "Ободочная кишка",
                "duodenum": "Терминальный отдел",
            },
        )
        self.assertIn("Прямая кишка=да", lines_profile[8])

    def test_resolve_column_mapping_save_normalizes_values(self):
        mapping, cells = resolve_column_mapping_save(
            current_cells={"study_no": "A1", "unknown": "X1"},
            new_mapping={"study_no": " № исследования ", "unknown": "bad", "doctor": " Врач "},
            new_cells={"study_no": "a5", "doctor": " b9 ", "unknown": "c1"},
        )

        self.assertEqual(mapping, {"study_no": "№ исследования", "doctor": "Врач"})
        self.assertEqual(cells, {"study_no": "A5", "doctor": "B9"})

    def test_resolve_column_mapping_save_keeps_current_cells_when_new_cells_missing(self):
        mapping, cells = resolve_column_mapping_save(
            current_cells={"study_no": "a1", "nurse": " c7 "},
            new_mapping={"study_no": "№", "nurse": "Медсестра"},
            new_cells=None,
        )

        self.assertEqual(mapping, {"study_no": "№", "nurse": "Медсестра"})
        self.assertEqual(cells, {"study_no": "A1", "nurse": "C7"})

    def test_resolve_column_mapping_save_with_non_dict_inputs(self):
        mapping, cells = resolve_column_mapping_save(
            current_cells=["bad"],
            new_mapping=["bad"],
            new_cells=["bad"],
        )
        self.assertEqual(mapping, {})
        self.assertEqual(cells, {})


if __name__ == "__main__":
    unittest.main()

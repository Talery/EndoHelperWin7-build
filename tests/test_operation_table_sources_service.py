import unittest

from endohelper.core.services.operation_table_sources_service import (
    OperationTableSource,
    normalize_operation_table_sources,
    resolve_operation_table_source,
)


class TestOperationTableSourcesService(unittest.TestCase):
    def test_normalize_sources_dedups_ids_and_resolves_default(self):
        sources, default_id = normalize_operation_table_sources(
            {
                "operation_default_table_source_id": "gastro_main",
                "operation_table_sources": [
                    {"id": "gastro_main", "title": "Гастро", "excel_path": "D:/g.xlsx"},
                    {"id": "gastro_main", "title": "dup", "excel_path": "D:/dup.xlsx"},
                    {"id": "colon_main", "title": "Колоно", "excel_path": "D:/c.xlsx"},
                ],
            }
        )

        self.assertEqual(default_id, "gastro_main")
        self.assertEqual([item.id for item in sources], ["gastro_main", "colon_main"])

    def test_normalize_sources_autoselects_first_default(self):
        sources, default_id = normalize_operation_table_sources(
            {
                "operation_table_sources": [
                    {"id": "a", "title": "A"},
                    {"id": "b", "title": "B"},
                ]
            }
        )

        self.assertEqual(len(sources), 2)
        self.assertEqual(default_id, "a")

    def test_normalize_sources_limits_operation_tables_to_three(self):
        sources, default_id = normalize_operation_table_sources(
            {
                "operation_table_sources": [
                    {"id": "a", "title": "A"},
                    {"id": "b", "title": "B"},
                    {"id": "c", "title": "C"},
                    {"id": "d", "title": "D"},
                ]
            }
        )

        self.assertEqual([item.id for item in sources], ["a", "b", "c"])
        self.assertEqual(default_id, "a")

    def test_resolve_source_prefers_base_source_id(self):
        source = resolve_operation_table_source(
            base_table_source_id="colon_main",
            sources=[
                {"id": "gastro_main", "title": "Гастро"},
                {"id": "colon_main", "title": "Колоно"},
            ],
            fallback_legacy_source={"id": "legacy", "title": "Legacy"},
        )

        self.assertIsInstance(source, OperationTableSource)
        self.assertEqual(source.id, "colon_main")

    def test_resolve_source_fallbacks_to_legacy_when_sources_empty(self):
        source = resolve_operation_table_source(
            base_table_source_id="",
            sources=[],
            fallback_legacy_source={
                "id": "legacy",
                "title": "Текущая таблица",
                "excel_path": "D:/legacy.xlsx",
                "sheet_name": "Лист1",
                "use_active_sheet": False,
                "column_mapping": {"study_no": "№"},
                "column_start_cells": {"study_no": "A5"},
            },
        )

        self.assertEqual(source.id, "legacy")
        self.assertEqual(source.excel_path, "D:/legacy.xlsx")


if __name__ == "__main__":
    unittest.main()

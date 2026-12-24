import json
import os
import tempfile
import unittest
import zipfile
from unittest import mock

from endohelper.core.services.profile_bundle_service import (
    IMPORT_MODE_MERGE,
    IMPORT_MODE_REPLACE,
    IMPORT_SCOPE_SETTINGS,
    build_import_preview_lines,
    export_profile_bundle,
    import_profile_bundle,
    preview_profile_bundle,
)
from endohelper.core.services.profile_service import PROFILE_GASTROSCOPY
from endohelper.core.errors import ValidationError


def _write_json(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def _read_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _write_text(path: str, value: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(value)


class TestProfileBundleService(unittest.TestCase):
    def test_export_profile_bundle_contains_manifest_and_profile_data(self):
        with tempfile.TemporaryDirectory() as src:
            _write_json(os.path.join(src, "settings.json"), {"sheet_name": "ЛистA"})
            _write_json(
                os.path.join(src, "replacements.json"),
                {"device": {"A": "1"}, "doctor": {}, "nurse": {}},
            )
            _write_text(
                os.path.join(src, "protocol_texts_gastroscopy", "esophagus.txt"),
                "Исходный текст",
            )

            bundle_path = os.path.join(src, "gastro.ehprofile.zip")
            result = export_profile_bundle(src, PROFILE_GASTROSCOPY, bundle_path)

            self.assertEqual(result.profile_ids, (PROFILE_GASTROSCOPY,))
            self.assertTrue(os.path.exists(bundle_path))

            with zipfile.ZipFile(bundle_path, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("manifest.json", names)
                self.assertIn("profiles/gastroscopy/settings.json", names)
                self.assertIn("profiles/gastroscopy/replacements.json", names)
                self.assertIn("profiles/gastroscopy/protocol_texts/esophagus.txt", names)
                manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                self.assertEqual(manifest.get("schema_version"), 1)
                self.assertEqual(manifest.get("bundle_type"), "single_profile")
                self.assertEqual(manifest.get("profiles")[0].get("profile_id"), PROFILE_GASTROSCOPY)

    def test_export_profile_bundle_discards_legacy_last_study_no(self):
        with tempfile.TemporaryDirectory() as src:
            _write_json(
                os.path.join(src, "settings.json"),
                {"sheet_name": "ЛистA", "last_study_no": "42", "custom_key": "keep"},
            )
            _write_json(
                os.path.join(src, "replacements.json"),
                {"device": {"A": "1"}, "doctor": {}, "nurse": {}},
            )

            bundle_path = os.path.join(src, "legacy.ehprofile.zip")
            export_profile_bundle(src, PROFILE_GASTROSCOPY, bundle_path)

            with zipfile.ZipFile(bundle_path, "r") as zf:
                settings = json.loads(
                    zf.read("profiles/gastroscopy/settings.json").decode("utf-8")
                )
            self.assertNotIn("last_study_no", settings)
            self.assertEqual(settings.get("sheet_name"), "ЛистA")
            self.assertEqual(settings.get("custom_key"), "keep")

    def test_import_profile_bundle_merge_keeps_existing_keys(self):
        with tempfile.TemporaryDirectory() as root:
            src = os.path.join(root, "src")
            dst = os.path.join(root, "dst")
            os.makedirs(src, exist_ok=True)
            os.makedirs(dst, exist_ok=True)

            _write_json(os.path.join(src, "settings.json"), {"sheet_name": "ЛистA", "auto_conclusion": True})
            _write_json(
                os.path.join(src, "replacements.json"),
                {"device": {"A": "1"}, "doctor": {}, "nurse": {}},
            )
            _write_text(
                os.path.join(src, "protocol_texts_gastroscopy", "esophagus.txt"),
                "source",
            )
            bundle_path = os.path.join(root, "merge.ehprofile.zip")
            export_profile_bundle(src, PROFILE_GASTROSCOPY, bundle_path)

            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "settings.json"),
                {"keep": "yes", "sheet_name": "OLD"},
            )
            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "replacements.json"),
                {"device": {"B": "2"}, "doctor": {}, "nurse": {}},
            )
            _write_text(
                os.path.join(dst, "protocol_texts_gastroscopy", "esophagus.txt"),
                "old",
            )
            _write_text(
                os.path.join(dst, "protocol_texts_gastroscopy", "custom_only.txt"),
                "custom",
            )

            result = import_profile_bundle(dst, bundle_path, mode=IMPORT_MODE_MERGE)
            self.assertEqual(result.mode, IMPORT_MODE_MERGE)
            self.assertEqual(result.profile_ids, (PROFILE_GASTROSCOPY,))

            settings = _read_json(os.path.join(dst, "profiles", "gastroscopy", "settings.json"))
            self.assertEqual(settings.get("sheet_name"), "ЛистA")
            self.assertEqual(settings.get("keep"), "yes")

            replacements = _read_json(os.path.join(dst, "profiles", "gastroscopy", "replacements.json"))
            self.assertEqual(replacements.get("device", {}).get("A"), "1")
            self.assertEqual(replacements.get("device", {}).get("B"), "2")

            with open(
                os.path.join(dst, "protocol_texts_gastroscopy", "esophagus.txt"),
                "r",
                encoding="utf-8",
            ) as f:
                self.assertEqual(f.read(), "source")
            self.assertTrue(os.path.exists(os.path.join(dst, "protocol_texts_gastroscopy", "custom_only.txt")))

    def test_import_profile_bundle_replace_overwrites_and_cleans_texts(self):
        with tempfile.TemporaryDirectory() as root:
            src = os.path.join(root, "src")
            dst = os.path.join(root, "dst")
            os.makedirs(src, exist_ok=True)
            os.makedirs(dst, exist_ok=True)

            _write_json(os.path.join(src, "settings.json"), {"sheet_name": "ЛистB"})
            _write_json(
                os.path.join(src, "replacements.json"),
                {"device": {"A": "1"}, "doctor": {}, "nurse": {}},
            )
            _write_text(
                os.path.join(src, "protocol_texts_gastroscopy", "esophagus.txt"),
                "source-replace",
            )
            bundle_path = os.path.join(root, "replace.ehprofile.zip")
            export_profile_bundle(src, PROFILE_GASTROSCOPY, bundle_path)

            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "settings.json"),
                {"keep": "yes"},
            )
            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "replacements.json"),
                {"device": {"B": "2"}, "doctor": {}, "nurse": {}},
            )
            _write_text(
                os.path.join(dst, "protocol_texts_gastroscopy", "old_only.txt"),
                "old",
            )

            result = import_profile_bundle(dst, bundle_path, mode=IMPORT_MODE_REPLACE)
            self.assertEqual(result.mode, IMPORT_MODE_REPLACE)

            settings = _read_json(os.path.join(dst, "profiles", "gastroscopy", "settings.json"))
            self.assertEqual(settings.get("sheet_name"), "ЛистB")
            self.assertNotIn("keep", settings)

            replacements = _read_json(os.path.join(dst, "profiles", "gastroscopy", "replacements.json"))
            self.assertEqual(replacements.get("device"), {"A": "1"})

            self.assertFalse(os.path.exists(os.path.join(dst, "protocol_texts_gastroscopy", "old_only.txt")))
            with open(
                os.path.join(dst, "protocol_texts_gastroscopy", "esophagus.txt"),
                "r",
                encoding="utf-8",
            ) as f:
                self.assertEqual(f.read(), "source-replace")

    def test_preview_profile_bundle_merge_reports_diff_counts(self):
        with tempfile.TemporaryDirectory() as root:
            src = os.path.join(root, "src")
            dst = os.path.join(root, "dst")
            os.makedirs(src, exist_ok=True)
            os.makedirs(dst, exist_ok=True)

            _write_json(os.path.join(src, "settings.json"), {"sheet_name": "ЛистA"})
            _write_json(
                os.path.join(src, "replacements.json"),
                {"device": {"A": "1"}, "doctor": {}, "nurse": {}},
            )
            _write_text(os.path.join(src, "protocol_texts_gastroscopy", "esophagus.txt"), "new")
            bundle_path = os.path.join(root, "preview.ehprofile.zip")
            export_profile_bundle(src, PROFILE_GASTROSCOPY, bundle_path)

            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "settings.json"),
                {"sheet_name": "OLD", "keep": "x"},
            )
            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "replacements.json"),
                {"device": {"A": "0", "B": "2"}, "doctor": {}, "nurse": {}},
            )
            _write_text(os.path.join(dst, "protocol_texts_gastroscopy", "esophagus.txt"), "old")
            _write_text(os.path.join(dst, "protocol_texts_gastroscopy", "custom_only.txt"), "custom")

            preview = preview_profile_bundle(dst, bundle_path, mode=IMPORT_MODE_MERGE)
            self.assertEqual(preview.mode, IMPORT_MODE_MERGE)
            self.assertEqual(preview.profile_ids, (PROFILE_GASTROSCOPY,))
            self.assertEqual(len(preview.profile_previews), 1)
            row = preview.profile_previews[0]
            self.assertEqual(row.settings_updated, 1)
            self.assertEqual(row.settings_removed, 0)
            self.assertEqual(row.replacements_added, 0)
            self.assertEqual(row.replacements_updated, 1)
            self.assertEqual(row.replacements_removed, 0)
            self.assertEqual(row.texts_updated, 1)
            self.assertEqual(row.texts_removed, 0)
            keys = {f"{r.scope}:{r.key}" for r in preview.diff_rows}
            self.assertIn("settings:sheet_name", keys)
            self.assertIn("replacements:device.A", keys)
            self.assertIn("texts:esophagus.txt", keys)

            lines = build_import_preview_lines(preview)
            self.assertTrue(any("Режим: merge" in line for line in lines))
            self.assertTrue(any("gastroscopy" in line for line in lines))

    def test_preview_profile_bundle_replace_reports_removals(self):
        with tempfile.TemporaryDirectory() as root:
            src = os.path.join(root, "src")
            dst = os.path.join(root, "dst")
            os.makedirs(src, exist_ok=True)
            os.makedirs(dst, exist_ok=True)

            _write_json(os.path.join(src, "settings.json"), {"sheet_name": "ЛистB"})
            _write_json(
                os.path.join(src, "replacements.json"),
                {"device": {"A": "1"}, "doctor": {}, "nurse": {}},
            )
            _write_text(os.path.join(src, "protocol_texts_gastroscopy", "esophagus.txt"), "new")
            bundle_path = os.path.join(root, "preview_replace.ehprofile.zip")
            export_profile_bundle(src, PROFILE_GASTROSCOPY, bundle_path)

            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "settings.json"),
                {"sheet_name": "OLD", "keep": "x"},
            )
            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "replacements.json"),
                {"device": {"A": "0", "B": "2"}, "doctor": {}, "nurse": {}},
            )
            _write_text(os.path.join(dst, "protocol_texts_gastroscopy", "esophagus.txt"), "old")
            _write_text(os.path.join(dst, "protocol_texts_gastroscopy", "custom_only.txt"), "custom")

            preview = preview_profile_bundle(dst, bundle_path, mode=IMPORT_MODE_REPLACE)
            row = preview.profile_previews[0]
            self.assertEqual(row.settings_removed, 1)
            self.assertEqual(row.replacements_removed, 1)
            self.assertEqual(row.texts_removed, 1)
            removed_keys = {
                f"{r.scope}:{r.key}"
                for r in preview.diff_rows
                if r.action == "remove"
            }
            self.assertIn("settings:keep", removed_keys)
            self.assertIn("replacements:device.B", removed_keys)
            self.assertIn("texts:custom_only.txt", removed_keys)

    def test_import_profile_bundle_rolls_back_changes_on_error(self):
        with tempfile.TemporaryDirectory() as root:
            src = os.path.join(root, "src")
            dst = os.path.join(root, "dst")
            os.makedirs(src, exist_ok=True)
            os.makedirs(dst, exist_ok=True)

            _write_json(os.path.join(src, "settings.json"), {"sheet_name": "NEW"})
            _write_json(
                os.path.join(src, "replacements.json"),
                {"device": {"A": "1"}, "doctor": {}, "nurse": {}},
            )
            _write_text(os.path.join(src, "protocol_texts_gastroscopy", "esophagus.txt"), "new-text")
            bundle_path = os.path.join(root, "rollback.ehprofile.zip")
            export_profile_bundle(src, PROFILE_GASTROSCOPY, bundle_path)

            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "settings.json"),
                {"sheet_name": "OLD", "keep": "x"},
            )
            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "replacements.json"),
                {"device": {"B": "2"}, "doctor": {}, "nurse": {}},
            )
            _write_text(os.path.join(dst, "protocol_texts_gastroscopy", "esophagus.txt"), "old-text")

            with mock.patch(
                "endohelper.core.services.profile_bundle_service._save_replacements_payload",
                side_effect=RuntimeError("forced error"),
            ):
                with self.assertRaisesRegex(RuntimeError, "forced error"):
                    import_profile_bundle(dst, bundle_path, mode=IMPORT_MODE_MERGE)

            settings = _read_json(os.path.join(dst, "profiles", "gastroscopy", "settings.json"))
            self.assertEqual(settings.get("sheet_name"), "OLD")
            self.assertEqual(settings.get("keep"), "x")

            replacements = _read_json(os.path.join(dst, "profiles", "gastroscopy", "replacements.json"))
            self.assertEqual(replacements.get("device"), {"B": "2"})

            with open(
                os.path.join(dst, "protocol_texts_gastroscopy", "esophagus.txt"),
                "r",
                encoding="utf-8",
            ) as f:
                self.assertEqual(f.read(), "old-text")

    def test_import_profile_bundle_blocks_path_traversal_members(self):
        with tempfile.TemporaryDirectory() as root:
            dst = os.path.join(root, "dst")
            os.makedirs(dst, exist_ok=True)
            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "settings.json"),
                {"sheet_name": "OLD"},
            )
            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "replacements.json"),
                {"device": {"B": "2"}, "doctor": {}, "nurse": {}},
            )

            bundle_path = os.path.join(root, "unsafe.ehprofile.zip")
            manifest = {
                "schema_version": 1,
                "profiles": [
                    {
                        "profile_id": PROFILE_GASTROSCOPY,
                        "settings_path": "profiles/gastroscopy/settings.json",
                        "replacements_path": "profiles/gastroscopy/replacements.json",
                        "protocol_texts_dir": "profiles/gastroscopy/protocol_texts",
                    }
                ],
            }
            with zipfile.ZipFile(bundle_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False))
                zf.writestr("profiles/gastroscopy/settings.json", json.dumps({"sheet_name": "NEW"}))
                zf.writestr(
                    "profiles/gastroscopy/replacements.json",
                    json.dumps({"device": {"A": "1"}, "doctor": {}, "nurse": {}}),
                )
                zf.writestr("profiles/gastroscopy/protocol_texts/../../outside.txt", "pwned")

            outside_path = os.path.join(root, "outside.txt")
            with self.assertRaises(ValidationError):
                import_profile_bundle(dst, bundle_path, mode=IMPORT_MODE_MERGE)

            self.assertFalse(os.path.exists(outside_path))
            settings = _read_json(os.path.join(dst, "profiles", "gastroscopy", "settings.json"))
            self.assertEqual(settings.get("sheet_name"), "OLD")

    def test_import_profile_bundle_replace_removes_existing_texts_when_bundle_has_none(self):
        with tempfile.TemporaryDirectory() as root:
            dst = os.path.join(root, "dst")
            os.makedirs(dst, exist_ok=True)
            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "settings.json"),
                {"keep": "yes"},
            )
            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "replacements.json"),
                {"device": {"B": "2"}, "doctor": {}, "nurse": {}},
            )
            old_text_path = os.path.join(dst, "protocol_texts_gastroscopy", "old_only.txt")
            _write_text(old_text_path, "old")

            bundle_path = os.path.join(root, "replace_no_texts.ehprofile.zip")
            manifest = {
                "schema_version": 1,
                "profiles": [
                    {
                        "profile_id": PROFILE_GASTROSCOPY,
                        "settings_path": "profiles/gastroscopy/settings.json",
                        "replacements_path": "profiles/gastroscopy/replacements.json",
                        "protocol_texts_dir": "profiles/gastroscopy/protocol_texts",
                    }
                ],
            }
            with zipfile.ZipFile(bundle_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False))
                zf.writestr("profiles/gastroscopy/settings.json", json.dumps({"sheet_name": "NEW"}))
                zf.writestr(
                    "profiles/gastroscopy/replacements.json",
                    json.dumps({"device": {"A": "1"}, "doctor": {}, "nurse": {}}),
                )

            import_profile_bundle(dst, bundle_path, mode=IMPORT_MODE_REPLACE)
            self.assertFalse(os.path.exists(old_text_path))
            self.assertFalse(os.path.isdir(os.path.join(dst, "protocol_texts_gastroscopy")))

    def test_import_profile_bundle_replace_rejects_malformed_required_json(self):
        with tempfile.TemporaryDirectory() as root:
            dst = os.path.join(root, "dst")
            os.makedirs(dst, exist_ok=True)
            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "settings.json"),
                {"sheet_name": "OLD", "keep": "x"},
            )
            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "replacements.json"),
                {"device": {"B": "2"}, "doctor": {}, "nurse": {}},
            )

            bundle_path = os.path.join(root, "bad_json.ehprofile.zip")
            manifest = {
                "schema_version": 1,
                "profiles": [
                    {
                        "profile_id": PROFILE_GASTROSCOPY,
                        "settings_path": "profiles/gastroscopy/settings.json",
                        "replacements_path": "profiles/gastroscopy/replacements.json",
                        "protocol_texts_dir": "profiles/gastroscopy/protocol_texts",
                    }
                ],
            }
            with zipfile.ZipFile(bundle_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False))
                zf.writestr("profiles/gastroscopy/settings.json", "{bad json")
                zf.writestr(
                    "profiles/gastroscopy/replacements.json",
                    json.dumps({"device": {"A": "1"}, "doctor": {}, "nurse": {}}),
                )

            with self.assertRaises(ValidationError):
                import_profile_bundle(dst, bundle_path, mode=IMPORT_MODE_REPLACE)

            settings = _read_json(os.path.join(dst, "profiles", "gastroscopy", "settings.json"))
            replacements = _read_json(os.path.join(dst, "profiles", "gastroscopy", "replacements.json"))
            self.assertEqual(settings.get("sheet_name"), "OLD")
            self.assertEqual(settings.get("keep"), "x")
            self.assertEqual(replacements.get("device"), {"B": "2"})

    def test_import_profile_bundle_can_limit_scopes(self):
        with tempfile.TemporaryDirectory() as root:
            src = os.path.join(root, "src")
            dst = os.path.join(root, "dst")
            os.makedirs(src, exist_ok=True)
            os.makedirs(dst, exist_ok=True)

            _write_json(os.path.join(src, "settings.json"), {"sheet_name": "NEW"})
            _write_json(
                os.path.join(src, "replacements.json"),
                {"device": {"A": "1"}, "doctor": {}, "nurse": {}},
            )
            _write_text(os.path.join(src, "protocol_texts_gastroscopy", "esophagus.txt"), "new-text")
            bundle_path = os.path.join(root, "scopes.ehprofile.zip")
            export_profile_bundle(src, PROFILE_GASTROSCOPY, bundle_path)

            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "settings.json"),
                {"sheet_name": "OLD"},
            )
            _write_json(
                os.path.join(dst, "profiles", "gastroscopy", "replacements.json"),
                {"device": {"B": "2"}, "doctor": {}, "nurse": {}},
            )
            _write_text(os.path.join(dst, "protocol_texts_gastroscopy", "esophagus.txt"), "old-text")

            import_profile_bundle(
                dst,
                bundle_path,
                mode=IMPORT_MODE_MERGE,
                include_scopes=(IMPORT_SCOPE_SETTINGS,),
            )

            settings = _read_json(os.path.join(dst, "profiles", "gastroscopy", "settings.json"))
            replacements = _read_json(os.path.join(dst, "profiles", "gastroscopy", "replacements.json"))
            with open(
                os.path.join(dst, "protocol_texts_gastroscopy", "esophagus.txt"),
                "r",
                encoding="utf-8",
            ) as f:
                text = f.read()

            self.assertEqual(settings.get("sheet_name"), "NEW")
            self.assertEqual(replacements.get("device"), {"B": "2"})
            self.assertEqual(text, "old-text")


if __name__ == "__main__":
    unittest.main()

import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from endohelper.core.services import compact_update, online_update, update_service
from endohelper.ui import online_updates


@contextmanager
def _frozen(arch):
    maxsize = (1 << 31) - 1 if arch == "x86" else (1 << 63) - 1
    with mock.patch.object(sys, "frozen", True, create=True), mock.patch.object(sys, "maxsize", maxsize):
        yield


class TestOnlineUpdate(unittest.TestCase):
    def test_check_for_online_updates_blocks_frozen_x86_before_network(self):
        app = SimpleNamespace(_online_update_running=False)
        for installed_version in ("2.1.6", "2.1.6-compact-test5"):
            with self.subTest(installed_version=installed_version), _frozen("x86"), mock.patch.object(
                online_updates.messagebox, "showinfo"
            ) as showinfo_mock, mock.patch.object(
                update_service, "resolve_current_app_dir"
            ) as resolve_mock, mock.patch.object(
                update_service, "get_running_app_version", return_value=installed_version
            ), mock.patch.object(
                compact_update, "check_for_patch", side_effect=AssertionError("network")
            ), mock.patch.object(
                online_updates, "check_for_patch", side_effect=AssertionError("network")
            ):
                online_updates.check_for_online_updates(app)

            showinfo_mock.assert_called_once()
            title, text = showinfo_mock.call_args[0]
            self.assertEqual(title, "Обновления")
            self.assertIn("x86", text)
            self.assertIn("полный ZIP x86", text)
            self.assertIn("новую", text)
            resolve_mock.assert_not_called()

    def test_offers_a_patch_for_the_installed_version_only(self):
        def release(version, base):
            return {
                "tag_name": f"v{version}",
                "assets": [{
                    "name": f"EndoHelper-{base}-to-{version}-delta-update.zip",
                    "state": "uploaded",
                    "size": 1024,
                    "digest": "sha256:" + "0" * 64,
                }],
            }

        releases = [release("2.1.2", "2.1.1"), release("2.1.1", "2.1.0")]
        with mock.patch.object(
            online_update, "_request", return_value=io.BytesIO(json.dumps(releases).encode()),
        ) as request:
            available = online_update.check_for_patch("2.1.0")

        self.assertEqual(available.latest_version, "2.1.2")
        self.assertEqual(available.patch.target_version, "2.1.1")
        request.assert_called_once_with(
            "https://api.github.com/repos/Talery/EndoHelper-releases/releases?per_page=30",
            metadata=True,
        )

    def test_downloads_and_applies_only_changed_program_files(self):
        with tempfile.TemporaryDirectory() as root:
            base = Path(root, "base")
            base.mkdir()
            (base / "EndoHelper.exe").write_bytes(b"first executable")
            (base / "engine.dll").write_bytes(b"same runtime")
            (base / "profiles").mkdir()
            (base / "profiles" / "settings.json").write_text("user settings", encoding="utf-8")
            new = Path(root, "source")
            shutil.copytree(base, new)
            (new / "EndoHelper.exe").write_bytes(b"second executable")
            (new / "profiles" / "settings.json").write_text("defaults", encoding="utf-8")
            path, manifest = update_service.build_update_bundle(
                str(new), root, target_version="2.1.1", base_dir=str(base), base_version="2.1.0",
            )
            self.assertEqual([entry.path for entry in manifest.files], ["EndoHelper.exe"])
            digest = update_service.compute_file_sha256(path)
            patch = online_update.AvailablePatch("2.1.0", "2.1.1", os.path.getsize(path), digest)
            workspace = update_service.ensure_update_workspace(root_dir=os.path.join(root, "updates"))
            with mock.patch.object(online_update, "ensure_update_workspace", return_value=workspace), mock.patch.object(
                online_update, "_request", return_value=io.BytesIO(Path(path).read_bytes()),
            ) as request:
                downloaded = online_update.download_patch(patch)
            request.assert_called_once_with(
                "https://github.com/Talery/EndoHelper-releases/releases/download/v2.1.1/"
                "EndoHelper-2.1.0-to-2.1.1-delta-update.zip",
            )

            update_service.apply_update_bundle(
                downloaded, str(base), current_version="2.1.0", workspace=workspace, expected_sha256=digest,
            )
            self.assertEqual((base / "EndoHelper.exe").read_bytes(), b"second executable")
            self.assertEqual((base / "engine.dll").read_bytes(), b"same runtime")
            self.assertEqual((base / "profiles" / "settings.json").read_text(encoding="utf-8"), "user settings")
            self.assertEqual(update_service.resolve_installed_version(str(base)), "2.1.1")

    def test_incomplete_download_leaves_no_queued_or_partial_file(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = update_service.ensure_update_workspace(root_dir=root)
            patch = online_update.AvailablePatch("2.1.0", "2.1.1", 20, "0" * 64)
            with mock.patch.object(online_update, "ensure_update_workspace", return_value=workspace), mock.patch.object(
                online_update, "_request", return_value=io.BytesIO(b"incomplete"),
            ), self.assertRaisesRegex(online_update.OnlineUpdateError, "не полностью"):
                online_update.download_patch(patch)
            self.assertEqual(list(Path(root, "downloads").iterdir()), [])
            self.assertEqual(list(Path(workspace.pending_dir).iterdir()), [])

import json
import os
import sys
import tempfile
import unittest
from contextlib import contextmanager
from unittest import mock

from endohelper import app as endo_app
from endohelper.core.services import update_service
from endohelper.core.services import update_service_runtime as update_runtime


def _write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


@contextmanager
def _frozen(arch):
    maxsize = (1 << 31) - 1 if arch == "x86" else (1 << 63) - 1
    with mock.patch.object(sys, "frozen", True, create=True), mock.patch.object(sys, "maxsize", maxsize):
        yield


class TestUpdateService(unittest.TestCase):
    def test_is_frozen_x86_uses_frozen_flag_and_process_bitness(self):
        self.assertFalse(update_service.is_frozen_x86())
        with _frozen("x86"):
            self.assertTrue(update_service.is_frozen_x86())
        with _frozen("x64"):
            self.assertFalse(update_service.is_frozen_x86())
        with mock.patch.object(sys, "frozen", False, create=True), mock.patch.object(
            sys, "maxsize", (1 << 31) - 1
        ):
            self.assertFalse(update_service.is_frozen_x86())

    def test_startup_preflight_skips_frozen_x86_before_workspace(self):
        with _frozen("x86"), mock.patch.object(
            update_runtime, "ensure_update_workspace"
        ) as workspace_mock:
            started = endo_app.run_startup_update_preflight()

        self.assertFalse(started)
        workspace_mock.assert_not_called()

    def test_startup_preflight_keeps_frozen_x64(self):
        with _frozen("x64"), mock.patch.object(
            update_service, "start_pending_update", return_value=True
        ) as start_mock:
            started = endo_app.run_startup_update_preflight()

        self.assertTrue(started)
        start_mock.assert_called_once_with()

    def test_start_pending_update_on_frozen_x86_leaves_pending_untouched(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            app_dir = os.path.join(temp_dir, "app")
            pending_root = os.path.join(temp_dir, "localappdata")
            env = {"LOCALAPPDATA": pending_root}
            workspace = update_service.ensure_update_workspace(env=env)
            os.makedirs(app_dir, exist_ok=True)
            pending_bundle = os.path.join(
                workspace.pending_dir, "EndoHelper-1.0.0-full-update.zip"
            )
            _write_text(pending_bundle, "bundle")
            popen_mock = mock.Mock()

            with _frozen("x86"), mock.patch.object(
                update_service, "show_update_message"
            ) as message_mock:
                started = update_service.start_pending_update(
                    app_dir,
                    env=env,
                    popen_factory=popen_mock,
                )

            self.assertFalse(started)
            popen_mock.assert_not_called()
            message_mock.assert_not_called()
            self.assertTrue(os.path.isfile(pending_bundle))
            self.assertFalse(os.path.exists(os.path.join(workspace.root, "deferred")))
            self.assertEqual(os.listdir(workspace.failed_dir), [])
            self.assertEqual(os.listdir(workspace.applied_dir), [])

    def test_is_protected_install_path_flags_program_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            env = {
                "ProgramFiles": os.path.join(temp_dir, "Program Files"),
                "ProgramFiles(x86)": os.path.join(temp_dir, "Program Files (x86)"),
                "SystemRoot": os.path.join(temp_dir, "Windows"),
            }
            protected_path = os.path.join(env["ProgramFiles"], "EndoHelper")
            self.assertTrue(update_service.is_protected_install_path(protected_path, env=env))
            self.assertFalse(
                update_service.is_protected_install_path(
                    os.path.join(temp_dir, "Apps", "EndoHelper"),
                    env=env,
                )
            )

    def test_build_update_bundle_excludes_updater_and_does_not_touch_source_manifest(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            dist_dir = os.path.join(temp_dir, "dist", "EndoHelper")
            output_dir = os.path.join(temp_dir, "dist", "updates")
            _write_text(os.path.join(dist_dir, "EndoHelper.exe"), "app")
            _write_text(os.path.join(dist_dir, "lib", "engine.dat"), "engine")
            _write_text(os.path.join(dist_dir, "EndoHelperUpdater.exe"), "updater")

            bundle_path, manifest = update_service.build_update_bundle(
                dist_dir,
                output_dir,
                target_version="1.2.3",
                changelog="- import fixed\n- updater added",
            )

            self.assertTrue(os.path.exists(bundle_path))
            self.assertEqual(manifest.package_type, update_service.PACKAGE_TYPE_FULL)
            self.assertEqual(manifest.changelog, "- import fixed\n- updater added")
            self.assertEqual(
                [entry.path for entry in manifest.files],
                ["EndoHelper.exe", "lib/engine.dat"],
            )

            manifest_path = os.path.join(dist_dir, update_service.UPDATE_MANIFEST_NAME)
            self.assertFalse(os.path.exists(manifest_path))

    def test_apply_full_bundle_updates_files_and_writes_manifest(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            app_dir = os.path.join(temp_dir, "app")
            dist_dir = os.path.join(temp_dir, "dist", "EndoHelper")
            output_dir = os.path.join(temp_dir, "dist", "updates")
            workspace_root = os.path.join(temp_dir, "workspace")
            workspace = update_service.ensure_update_workspace(root_dir=workspace_root)

            _write_text(os.path.join(app_dir, "EndoHelper.exe"), "old-app")
            _write_text(os.path.join(app_dir, "lib", "engine.dat"), "old-engine")
            _write_text(os.path.join(dist_dir, "EndoHelper.exe"), "new-app")
            _write_text(os.path.join(dist_dir, "lib", "engine.dat"), "new-engine")

            bundle_path, _manifest = update_service.build_update_bundle(
                dist_dir,
                output_dir,
                target_version="1.1.0",
            )
            result = update_service.apply_update_bundle(
                bundle_path,
                app_dir,
                current_version="1.0.0",
                workspace=workspace,
            )

            with open(os.path.join(app_dir, "EndoHelper.exe"), "r", encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "new-app")
            with open(os.path.join(app_dir, "lib", "engine.dat"), "r", encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "new-engine")
            self.assertEqual(result.manifest.target_version, "1.1.0")
            self.assertTrue(os.path.exists(os.path.join(app_dir, update_service.UPDATE_MANIFEST_NAME)))
            self.assertTrue(result.bundle_archive_path.startswith(workspace.applied_dir))

    def test_apply_delta_bundle_rejects_base_version_mismatch(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            base_dir = os.path.join(temp_dir, "base")
            dist_dir = os.path.join(temp_dir, "dist", "EndoHelper")
            output_dir = os.path.join(temp_dir, "dist", "updates")
            app_dir = os.path.join(temp_dir, "app")
            workspace = update_service.ensure_update_workspace(root_dir=os.path.join(temp_dir, "workspace"))

            _write_text(os.path.join(base_dir, "EndoHelper.exe"), "v1")
            _write_text(os.path.join(dist_dir, "EndoHelper.exe"), "v2")
            _write_text(os.path.join(app_dir, "EndoHelper.exe"), "old-installed")

            bundle_path, manifest = update_service.build_update_bundle(
                dist_dir,
                output_dir,
                target_version="1.1.0",
                base_dir=base_dir,
                base_version="1.0.0",
            )

            self.assertEqual(manifest.package_type, update_service.PACKAGE_TYPE_DELTA)
            with self.assertRaises(ValueError):
                update_service.apply_update_bundle(
                    bundle_path,
                    app_dir,
                    current_version="0.9.0",
                    workspace=workspace,
                )

            with open(os.path.join(app_dir, "EndoHelper.exe"), "r", encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "old-installed")

    def test_failure_before_backup_keeps_the_existing_program(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            app_dir = os.path.join(temp_dir, "app")
            source_dir = os.path.join(temp_dir, "source")
            existing = os.path.join(app_dir, "EndoHelper.exe")
            _write_text(existing, "current")
            _write_text(os.path.join(source_dir, "EndoHelper.exe"), "next")
            bundle, _ = update_service.build_update_bundle(source_dir, temp_dir, target_version="2.1.1")
            workspace = update_service.ensure_update_workspace(root_dir=os.path.join(temp_dir, "updates"))

            with mock.patch.object(
                update_runtime, "extract_bundle_payload", side_effect=OSError("disk error"),
            ), self.assertRaisesRegex(OSError, "disk error"):
                update_service.apply_update_bundle(bundle, app_dir, current_version="2.1.0", workspace=workspace)

            with open(existing, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "current")

    def test_apply_update_rolls_back_if_install_fails(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            app_dir = os.path.join(temp_dir, "app")
            dist_dir = os.path.join(temp_dir, "dist", "EndoHelper")
            output_dir = os.path.join(temp_dir, "dist", "updates")
            workspace = update_service.ensure_update_workspace(root_dir=os.path.join(temp_dir, "workspace"))

            _write_text(os.path.join(app_dir, "EndoHelper.exe"), "old-app")
            _write_text(os.path.join(app_dir, "lib", "engine.dat"), "old-engine")
            _write_text(os.path.join(dist_dir, "EndoHelper.exe"), "new-app")
            _write_text(os.path.join(dist_dir, "lib", "engine.dat"), "new-engine")

            bundle_path, _manifest = update_service.build_update_bundle(
                dist_dir,
                output_dir,
                target_version="1.1.0",
            )

            original_install = update_runtime.install_staged_file
            call_counter = {"count": 0}

            def flaky_install(staged_path, target_path):
                call_counter["count"] += 1
                if call_counter["count"] == 2:
                    raise RuntimeError("boom")
                return original_install(staged_path, target_path)

            with mock.patch.object(
                update_runtime,
                "install_staged_file",
                side_effect=flaky_install,
            ):
                with self.assertRaises(RuntimeError):
                    update_service.apply_update_bundle(
                        bundle_path,
                        app_dir,
                        current_version="1.0.0",
                        workspace=workspace,
                    )

            with open(os.path.join(app_dir, "EndoHelper.exe"), "r", encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "old-app")
            with open(os.path.join(app_dir, "lib", "engine.dat"), "r", encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "old-engine")

    def test_start_pending_update_launches_updater_command(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            app_dir = os.path.join(temp_dir, "app")
            dist_dir = os.path.join(temp_dir, "dist", "EndoHelper")
            output_dir = os.path.join(temp_dir, "updates-out")
            pending_root = os.path.join(temp_dir, "localappdata")
            env = {"LOCALAPPDATA": pending_root}
            workspace = update_service.ensure_update_workspace(env=env)

            _write_text(os.path.join(app_dir, "gui.py"), "print('stub')")
            _write_text(os.path.join(dist_dir, "EndoHelper.exe"), "new-app")
            bundle_path, _manifest = update_service.build_update_bundle(
                dist_dir,
                output_dir,
                target_version="1.0.1",
            )
            pending_bundle = os.path.join(workspace.pending_dir, os.path.basename(bundle_path))
            os.replace(bundle_path, pending_bundle)

            launched = {}

            def fake_popen(command, cwd=None, close_fds=True):
                launched["command"] = list(command)
                launched["cwd"] = cwd
                launched["close_fds"] = close_fds
                return object()

            with mock.patch.object(
                update_runtime,
                "build_updater_command",
                side_effect=lambda bundle_path, **kwargs: ["updater.exe", "--apply", bundle_path],
            ), mock.patch.object(
                update_runtime,
                "resolve_installed_version",
                return_value="1.0.0",
            ):
                started = update_service.start_pending_update(
                    app_dir,
                    env=env,
                    popen_factory=fake_popen,
                )

            self.assertTrue(started)
            deferred = os.path.join(workspace.root, "deferred", os.path.basename(pending_bundle))
            self.assertEqual(launched["command"], ["updater.exe", "--apply", deferred])
            self.assertTrue(os.path.isfile(deferred))
            self.assertFalse(update_service.start_pending_update(app_dir, env=env, popen_factory=fake_popen))
            self.assertEqual(launched["cwd"], os.path.abspath(app_dir))

    def test_start_pending_update_prefers_bundle_from_app_root(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            app_dir = os.path.join(temp_dir, "app")
            dist_dir = os.path.join(temp_dir, "dist", "EndoHelper")
            output_dir = os.path.join(temp_dir, "updates-out")
            pending_root = os.path.join(temp_dir, "localappdata")
            env = {"LOCALAPPDATA": pending_root}
            workspace = update_service.ensure_update_workspace(env=env)

            _write_text(os.path.join(app_dir, "gui.py"), "print('stub')")
            _write_text(os.path.join(dist_dir, "EndoHelper.exe"), "new-app")
            bundle_path, _manifest = update_service.build_update_bundle(
                dist_dir,
                output_dir,
                target_version="1.0.1",
            )
            root_bundle = os.path.join(app_dir, os.path.basename(bundle_path))
            pending_bundle = os.path.join(workspace.pending_dir, os.path.basename(bundle_path))
            os.makedirs(app_dir, exist_ok=True)
            _write_text(os.path.join(workspace.pending_dir, "placeholder.txt"), "x")
            with open(bundle_path, "rb") as source, open(root_bundle, "wb") as target:
                target.write(source.read())
            os.replace(bundle_path, pending_bundle)

            launched = {}

            def fake_popen(command, cwd=None, close_fds=True):
                launched["command"] = list(command)
                launched["cwd"] = cwd
                return object()

            with mock.patch.object(
                update_runtime,
                "build_updater_command",
                side_effect=lambda bundle_path, app_dir, current_version: ["updater.exe", "--apply", bundle_path],
            ), mock.patch.object(
                update_runtime,
                "resolve_installed_version",
                return_value="1.0.0",
            ):
                started = update_service.start_pending_update(
                    app_dir,
                    env=env,
                    popen_factory=fake_popen,
                )

            self.assertTrue(started)
            self.assertFalse(os.path.exists(root_bundle))
            self.assertTrue(os.path.exists(pending_bundle))
            self.assertTrue(os.path.isfile(launched["command"][-1]))
            self.assertEqual(launched["cwd"], os.path.abspath(app_dir))

    def test_find_app_root_update_bundle_ignores_non_update_zip(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            _write_text(os.path.join(temp_dir, "notes.zip"), "ignore")
            _write_text(os.path.join(temp_dir, "EndoHelper-1.0.0-full-update.zip"), "use")

            bundle_path = update_runtime.find_app_root_update_bundle(temp_dir)

            self.assertEqual(
                bundle_path,
                os.path.join(temp_dir, "EndoHelper-1.0.0-full-update.zip"),
            )

    def test_format_update_confirmation_text_shows_versions_and_changelog(self):
        manifest = update_service.UpdateManifest(
            product=update_service.APP_PRODUCT,
            package_type=update_service.PACKAGE_TYPE_FULL,
            target_version="1.2.0",
            build_id="20260321123000",
            launch_executable=update_service.MAIN_EXE_NAME,
            changelog="- import fixed\n- changelog added",
            files=(),
        )

        text = update_service.format_update_confirmation_text(manifest, "1.1.0")

        self.assertIn("1.1.0 -> 1.2.0", text)
        self.assertIn("import fixed", text)
        self.assertTrue(text.strip().endswith("?"))

    def test_resolve_embedded_bundle_path_prefers_env_override(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            bundle_path = os.path.join(temp_dir, "embedded.zip")
            _write_text(bundle_path, "bundle")

            resolved = update_service.resolve_embedded_bundle_path(
                env={update_service.EMBEDDED_BUNDLE_ENV: bundle_path}
            )

            self.assertEqual(resolved, os.path.abspath(bundle_path))

    def test_resolve_installation_dir_accepts_parent_of_current_process(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            app_dir = os.path.join(temp_dir, "EndoHelper")
            updates_dir = os.path.join(app_dir, "updates")
            os.makedirs(updates_dir, exist_ok=True)
            _write_text(os.path.join(app_dir, update_service.MAIN_EXE_NAME), "app")

            resolved = update_service.resolve_installation_dir(
                current_process_dir=updates_dir,
                working_dir=temp_dir,
            )

            self.assertEqual(resolved, os.path.abspath(app_dir))

    def test_resolve_update_source_prefers_embedded_bundle(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            bundle_path = os.path.join(temp_dir, update_service.EMBEDDED_BUNDLE_NAME)
            _write_text(bundle_path, "bundle")
            workspace = update_service.ensure_update_workspace(root_dir=os.path.join(temp_dir, "workspace"))

            source = update_service.resolve_update_source(
                workspace=workspace,
                env={update_service.EMBEDDED_BUNDLE_ENV: bundle_path},
            )

            self.assertIsNotNone(source)
            self.assertEqual(source.kind, "embedded")
            self.assertTrue(source.preserve_source)
            self.assertEqual(source.bundle_path, os.path.abspath(bundle_path))

    def test_materialize_update_source_copies_preserved_bundle(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            bundle_path = os.path.join(temp_dir, "embedded.zip")
            _write_text(bundle_path, "bundle")
            workspace = update_service.ensure_update_workspace(root_dir=os.path.join(temp_dir, "workspace"))
            source = update_service.ResolvedUpdateSource(
                kind="embedded",
                bundle_path=bundle_path,
                preserve_source=True,
            )

            materialized = update_service.materialize_update_source(source, workspace)

            self.assertTrue(os.path.exists(materialized))
            self.assertTrue(os.path.exists(bundle_path))
            with open(materialized, "r", encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "bundle")


if __name__ == "__main__":
    unittest.main()


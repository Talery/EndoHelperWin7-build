import os
import subprocess
import sys
import tempfile
import unittest
from argparse import Namespace

from scripts import build_update_bundle


class TestBuildUpdateBundleScript(unittest.TestCase):
    def test_help_runs_without_pythonpath_bootstrap(self):
        project_root = os.path.dirname(os.path.dirname(__file__))
        script_path = os.path.join(project_root, "scripts", "build_update_bundle.py")
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)

        result = subprocess.run(
            [sys.executable, script_path, "--help"],
            cwd=project_root,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("--dist-dir", result.stdout)

    def test_resolve_changelog_reads_explicit_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            changelog_path = os.path.join(temp_dir, "release-notes.txt")
            with open(changelog_path, "w", encoding="utf-8") as handle:
                handle.write("- Исправлен updater\n- Добавлен changelog\n")

            changelog = build_update_bundle.resolve_changelog(
                Namespace(
                    changelog_text="",
                    changelog_file=changelog_path,
                )
            )

        self.assertEqual(changelog, "- Исправлен updater\n- Добавлен changelog")

    def test_build_batch_declares_standalone_updater_artifact_flow(self):
        project_root = os.path.dirname(os.path.dirname(__file__))
        batch_path = os.path.join(project_root, "build_win7_onedir.bat")

        with open(batch_path, "r", encoding="utf-8") as handle:
            text = handle.read()

        self.assertIn("ENDOHELPER_EMBEDDED_BUNDLE_PATH", text)
        self.assertIn("ENDOHELPER_UPDATER_EXE_NAME", text)
        self.assertIn("EndoHelperUpdater-%APP_VERSION%", text)
        self.assertIn("dist\\updates\\%STANDALONE_UPDATER_NAME%.exe", text)


if __name__ == "__main__":
    unittest.main()

import io
import sys
import unittest
from contextlib import contextmanager, redirect_stdout
from unittest import mock

from endohelper import updater_cli
from endohelper.core.services import update_service


@contextmanager
def _frozen(arch):
    maxsize = (1 << 31) - 1 if arch == "x86" else (1 << 63) - 1
    with mock.patch.object(sys, "frozen", True, create=True), mock.patch.object(sys, "maxsize", maxsize):
        yield


class TestUpdaterCli(unittest.TestCase):
    def test_main_blocks_frozen_x86_before_any_launch_work(self):
        with _frozen("x86"), mock.patch.object(
            updater_cli, "prepare_launch_args"
        ) as prepare_mock, mock.patch.object(
            updater_cli, "ensure_update_workspace"
        ) as workspace_mock, mock.patch.object(
            updater_cli, "show_update_message"
        ) as message_mock:
            code = updater_cli.main(["--app-dir", "D:\\App", "--apply", "C:\\bundle.zip"])

        self.assertEqual(code, 1)
        prepare_mock.assert_not_called()
        workspace_mock.assert_not_called()
        title, text = message_mock.call_args[0]
        self.assertEqual(title, "EndoHelper update")
        self.assertIn("x86", text)
        self.assertIn("полный ZIP x86", text)
        self.assertIn("новую", text)

    def test_main_help_is_preserved_on_frozen_x86(self):
        output = io.StringIO()
        with _frozen("x86"), redirect_stdout(output), mock.patch.object(
            updater_cli, "show_update_message"
        ) as message_mock:
            with self.assertRaises(SystemExit) as ctx:
                updater_cli.main(["--help"])

        self.assertEqual(ctx.exception.code, 0)
        self.assertIn("usage:", output.getvalue().lower())
        message_mock.assert_not_called()

    def test_main_allows_frozen_x64(self):
        with _frozen("x64"), mock.patch.object(
            updater_cli, "prepare_launch_args", return_value=None
        ) as prepare_mock, mock.patch.object(
            updater_cli, "show_update_message"
        ) as message_mock:
            code = updater_cli.main([])

        self.assertEqual(code, 0)
        prepare_mock.assert_called_once()
        message_mock.assert_not_called()

    def test_resolve_target_app_dir_uses_manual_picker_when_auto_detection_fails(self):
        with mock.patch("endohelper.updater_cli.resolve_current_app_dir", return_value="D:\\Downloads"), mock.patch(
            "endohelper.updater_cli.resolve_installation_dir",
            side_effect=[None, "D:\\App"],
        ), mock.patch("endohelper.updater_cli.select_app_dir_dialog", return_value="D:\\App"):
            app_dir = updater_cli.resolve_target_app_dir(
                updater_cli.build_argument_parser().parse_args([])
            )

        self.assertEqual(app_dir, "D:\\App")

    def test_prepare_launch_args_opens_manual_selection_window(self):
        args = updater_cli.build_argument_parser().parse_args([])

        with mock.patch(
            "endohelper.updater_cli.build_manual_selection_defaults",
            return_value=("D:\\App", "D:\\updates\\bundle.zip"),
        ), mock.patch(
            "endohelper.updater_cli.prompt_updater_manual_selection",
            return_value=mock.Mock(app_dir="D:\\App", bundle_path="D:\\updates\\bundle.zip"),
        ) as prompt_mock:
            prepared_args = updater_cli.prepare_launch_args(args)

        self.assertIs(prepared_args, args)
        self.assertEqual(args.app_dir, "D:\\App")
        self.assertEqual(args.bundle_path, "D:\\updates\\bundle.zip")
        prompt_mock.assert_called_once_with(
            initial_app_dir="D:\\App",
            initial_bundle_path="D:\\updates\\bundle.zip",
        )

    def test_main_returns_zero_when_manual_selection_is_canceled(self):
        with mock.patch("endohelper.updater_cli.prepare_launch_args", return_value=None):
            code = updater_cli.main([])

        self.assertEqual(code, 0)

    def test_main_without_args_uses_selected_bundle_source(self):
        manifest = update_service.UpdateManifest(
            product=update_service.APP_PRODUCT,
            package_type=update_service.PACKAGE_TYPE_FULL,
            target_version="1.0.1",
            build_id="20260408090000",
            launch_executable=update_service.MAIN_EXE_NAME,
            changelog="manual standalone launch",
            files=(),
        )
        args = updater_cli.build_argument_parser().parse_args([])
        args.app_dir = "D:\\App"
        args.bundle_path = "C:\\workspace\\selected-update.zip"

        with mock.patch("endohelper.updater_cli.prepare_launch_args", return_value=args), mock.patch(
            "endohelper.updater_cli.resolve_installation_dir",
            return_value="D:\\App",
        ), mock.patch(
            "endohelper.updater_cli.resolve_update_source",
            return_value=update_service.ResolvedUpdateSource("explicit", "C:\\workspace\\selected-update.zip", False),
        ), mock.patch("endohelper.updater_cli.materialize_update_source", return_value="C:\\workspace\\selected-update.zip"), mock.patch(
            "endohelper.updater_cli.load_bundle_manifest",
            return_value=manifest,
        ), mock.patch(
            "endohelper.updater_cli.resolve_installed_version",
            return_value="1.0.0",
        ), mock.patch(
            "endohelper.updater_cli.ask_update_confirmation",
            return_value=False,
        ) as confirm_mock:
            code = updater_cli.main([])

        self.assertEqual(code, 0)
        title, text = confirm_mock.call_args[0]
        self.assertEqual(title, "EndoHelper update")
        self.assertIn("1.0.0 -> 1.0.1", text)
        self.assertIn("D:\\App", text)
        self.assertIn("explicit", text)

    def test_main_shows_message_when_update_source_missing(self):
        args = updater_cli.build_argument_parser().parse_args(["--app-dir", "D:\\App"])

        with mock.patch("endohelper.updater_cli.prepare_launch_args", return_value=args), mock.patch(
            "endohelper.updater_cli.resolve_update_source",
            return_value=None,
        ), mock.patch(
            "endohelper.updater_cli.show_update_message"
        ) as message_mock:
            code = updater_cli.main(["--app-dir", "D:\\App"])

        self.assertEqual(code, 1)
        title, text = message_mock.call_args[0]
        self.assertEqual(title, "EndoHelper update")
        self.assertIn("встроенный", text)

    def test_main_blocks_protected_install_path(self):
        args = updater_cli.build_argument_parser().parse_args([])
        args.app_dir = "C:\\Program Files\\EndoHelper"
        args.bundle_path = "C:\\workspace\\selected-update.zip"

        with mock.patch("endohelper.updater_cli.prepare_launch_args", return_value=args), mock.patch(
            "endohelper.updater_cli.resolve_update_source",
            return_value=update_service.ResolvedUpdateSource("explicit", "C:\\workspace\\selected-update.zip", False),
        ), mock.patch("endohelper.updater_cli.is_protected_install_path", return_value=True), mock.patch(
            "endohelper.updater_cli.show_update_message"
        ) as message_mock:
            code = updater_cli.main([])

        self.assertEqual(code, 1)
        title, text = message_mock.call_args[0]
        self.assertEqual(title, "EndoHelper update")
        self.assertIn("Program Files", text)

    def test_main_shows_success_message_after_apply(self):
        manifest = update_service.UpdateManifest(
            product=update_service.APP_PRODUCT,
            package_type=update_service.PACKAGE_TYPE_FULL,
            target_version="1.1.0",
            build_id="20260408100000",
            launch_executable=update_service.MAIN_EXE_NAME,
            changelog="release notes",
            files=(),
        )
        result = update_service.UpdateApplyResult(
            manifest=manifest,
            bundle_archive_path="archive.zip",
            applied_files=("EndoHelper.exe",),
            removed_files=(),
        )
        args = updater_cli.build_argument_parser().parse_args(["--restart-cmd-json", "[\"EndoHelper.exe\"]"])
        args.app_dir = "D:\\App"
        args.bundle_path = "bundle.zip"

        with mock.patch("endohelper.updater_cli.prepare_launch_args", return_value=args), mock.patch(
            "endohelper.updater_cli.resolve_installation_dir",
            return_value="D:\\App",
        ), mock.patch(
            "endohelper.updater_cli.resolve_update_source",
            return_value=update_service.ResolvedUpdateSource("explicit", "bundle.zip", False),
        ), mock.patch("endohelper.updater_cli.materialize_update_source", return_value="bundle.zip"), mock.patch(
            "endohelper.updater_cli.load_bundle_manifest",
            return_value=manifest,
        ), mock.patch(
            "endohelper.updater_cli.resolve_installed_version",
            return_value="1.0.0",
        ), mock.patch(
            "endohelper.updater_cli.ask_update_confirmation",
            return_value=True,
        ), mock.patch("endohelper.updater_cli.apply_update_bundle", return_value=result), mock.patch(
            "endohelper.updater_cli.show_update_message"
        ) as message_mock, mock.patch("endohelper.updater_cli.restart_application") as restart_mock:
            code = updater_cli.main(["--restart-cmd-json", "[\"EndoHelper.exe\"]"])

        self.assertEqual(code, 0)
        title, text = message_mock.call_args[0]
        self.assertEqual(title, "EndoHelper update")
        self.assertIn("1.1.0", text)
        restart_mock.assert_called_once_with(["EndoHelper.exe"], "D:\\App")

    def test_main_shows_error_message_when_apply_fails(self):
        manifest = update_service.UpdateManifest(
            product=update_service.APP_PRODUCT,
            package_type=update_service.PACKAGE_TYPE_FULL,
            target_version="1.1.0",
            build_id="20260408101500",
            launch_executable=update_service.MAIN_EXE_NAME,
            changelog="",
            files=(),
        )
        args = updater_cli.build_argument_parser().parse_args([])
        args.app_dir = "D:\\App"
        args.bundle_path = "bundle.zip"

        with mock.patch("endohelper.updater_cli.prepare_launch_args", return_value=args), mock.patch(
            "endohelper.updater_cli.resolve_installation_dir",
            return_value="D:\\App",
        ), mock.patch(
            "endohelper.updater_cli.resolve_update_source",
            return_value=update_service.ResolvedUpdateSource("explicit", "bundle.zip", False),
        ), mock.patch("endohelper.updater_cli.materialize_update_source", return_value="bundle.zip"), mock.patch(
            "endohelper.updater_cli.load_bundle_manifest",
            return_value=manifest,
        ), mock.patch(
            "endohelper.updater_cli.resolve_installed_version",
            return_value="1.0.0",
        ), mock.patch(
            "endohelper.updater_cli.ask_update_confirmation",
            return_value=True,
        ), mock.patch("endohelper.updater_cli.apply_update_bundle", side_effect=RuntimeError("boom")), mock.patch(
            "endohelper.updater_cli.show_update_message"
        ) as message_mock:
            code = updater_cli.main([])

        self.assertEqual(code, 1)
        title, text = message_mock.call_args[0]
        self.assertEqual(title, "EndoHelper update")
        self.assertIn("boom", text)


if __name__ == "__main__":
    unittest.main()

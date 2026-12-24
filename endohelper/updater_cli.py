from __future__ import annotations

import argparse
import logging
import os
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

from endohelper.core.services.update_service import (
    ResolvedUpdateSource,
    UPDATE_DISABLED_X86_MESSAGE,
    UpdateManifest,
    apply_update_bundle,
    ask_update_confirmation,
    ensure_update_workspace,
    format_update_confirmation_text,
    is_frozen_x86,
    is_protected_install_path,
    load_bundle_manifest,
    materialize_update_source,
    parse_restart_command,
    resolve_current_app_dir,
    resolve_installation_dir,
    resolve_installed_version,
    resolve_update_source,
    restart_application,
    show_update_message,
)
from endohelper.ui.app_utils_logging import setup_file_logger
from endohelper.ui.updater_manual_window import prompt_updater_manual_selection


def setup_updater_logger() -> logging.Logger:
    return setup_file_logger("endohelper.updater", "endohelper-updater.log")


LOGGER = setup_updater_logger()


@dataclass(frozen=True)
class LaunchContext:
    source: ResolvedUpdateSource
    app_dir: str
    current_version: Optional[str]
    restart_cmd: List[str]


def requires_manual_selection(args: argparse.Namespace) -> bool:
    return not (str(args.bundle_path or "").strip() and str(args.app_dir or "").strip())


def resolve_manual_bundle_default(args: argparse.Namespace, app_dir: str) -> str:
    explicit_bundle_path = str(args.bundle_path or "").strip()
    if explicit_bundle_path:
        return os.path.abspath(explicit_bundle_path)

    workspace = ensure_update_workspace()
    if app_dir:
        source = resolve_update_source(
            app_dir=app_dir,
            workspace=workspace,
            allow_embedded=False,
        )
        if source:
            return os.path.abspath(source.bundle_path)

    source = resolve_update_source(
        app_dir="",
        workspace=workspace,
        allow_embedded=False,
    )
    if source:
        return os.path.abspath(source.bundle_path)

    source = resolve_update_source(
        app_dir=app_dir,
        workspace=workspace,
        allow_embedded=True,
    )
    if source:
        return os.path.abspath(source.bundle_path)
    return ""


def build_manual_selection_defaults(args: argparse.Namespace) -> Tuple[str, str]:
    current_process_dir = resolve_current_app_dir()
    working_dir = os.path.abspath(os.getcwd())
    explicit_app_dir = str(args.app_dir or "").strip()
    app_dir = resolve_installation_dir(
        explicit_app_dir=str(args.app_dir or "").strip(),
        current_process_dir=current_process_dir,
        working_dir=working_dir,
    )
    if not app_dir and explicit_app_dir:
        app_dir = os.path.abspath(explicit_app_dir)
    bundle_path = resolve_manual_bundle_default(args, app_dir)
    return app_dir, bundle_path


def prepare_launch_args(args: argparse.Namespace) -> Optional[argparse.Namespace]:
    if not requires_manual_selection(args):
        return args

    initial_app_dir, initial_bundle_path = build_manual_selection_defaults(args)
    selection = prompt_updater_manual_selection(
        initial_app_dir=initial_app_dir,
        initial_bundle_path=initial_bundle_path,
    )
    if selection is None:
        LOGGER.info("Updater launch canceled before confirmation")
        return None
    args.app_dir = selection.app_dir
    args.bundle_path = selection.bundle_path
    return args


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Apply an EndoHelper update.")
    parser.add_argument("--apply", dest="bundle_path", default="", help="Path to update zip bundle.")
    parser.add_argument("--app-dir", default="", help="Application directory to update.")
    parser.add_argument(
        "--current-version",
        default="",
        help="Version currently installed before the update starts.",
    )
    parser.add_argument(
        "--restart-cmd-json",
        default="",
        help="JSON-encoded command to restart EndoHelper after a successful update.",
    )
    parser.add_argument("--wait-pid", type=int, default=0, help="Wait for this EndoHelper process to exit.")
    parser.add_argument("--expected-sha256", default="", help="Expected digest from the verified release channel.")
    return parser


def wait_for_application_exit(pid: int) -> None:
    import win32api
    import win32event
    from pywintypes import error as Win32Error

    try:
        process = win32api.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
    except Win32Error as exc:
        if exc.winerror == 87:  # The process already exited.
            return
        raise
    try:
        if win32event.WaitForSingleObject(process, 30000) != win32event.WAIT_OBJECT_0:
            raise RuntimeError("Эндохелпер ещё работает. Обновление не применено.")
    finally:
        process.Close()


def select_app_dir_dialog(initial_dir: str = "") -> str:
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        try:
            root.attributes("-topmost", True)
        except Exception:
            LOGGER.debug("Failed to set topmost flag for app dir picker", exc_info=True)
        try:
            selected = filedialog.askdirectory(
                title="Выберите папку установленного EndoHelper",
                initialdir=initial_dir or os.getcwd(),
                mustexist=True,
            )
        finally:
            root.destroy()
    except Exception:
        LOGGER.exception("Failed to show app dir picker dialog")
        return ""
    return str(selected or "").strip()


def resolve_target_app_dir(args: argparse.Namespace) -> str:
    explicit_app_dir = str(args.app_dir or "").strip()
    current_process_dir = resolve_current_app_dir()
    working_dir = os.path.abspath(os.getcwd())
    app_dir = resolve_installation_dir(
        explicit_app_dir=explicit_app_dir,
        current_process_dir=current_process_dir,
        working_dir=working_dir,
    )
    if app_dir:
        return app_dir

    selected_dir = select_app_dir_dialog(initial_dir=current_process_dir or working_dir)
    if selected_dir:
        app_dir = resolve_installation_dir(
            explicit_app_dir=selected_dir,
            current_process_dir="",
            working_dir="",
        )
        if app_dir:
            LOGGER.info("Resolved installed app dir from manual picker app_dir=%s", app_dir)
            return app_dir
    raise ValueError(
        "Не удалось определить папку установленного EndoHelper. "
        "Укажите её через --app-dir или выберите каталог вручную."
    )


def resolve_launch_context(args: argparse.Namespace) -> LaunchContext:
    app_dir = resolve_target_app_dir(args)
    workspace = ensure_update_workspace()
    source = resolve_update_source(
        explicit_bundle_path=str(args.bundle_path or "").strip(),
        app_dir=app_dir,
        workspace=workspace,
    )
    if not source:
        raise FileNotFoundError(
            "Не найден ни встроенный пакет обновления, ни внешний zip-пакет "
            "EndoHelper-<version>-<full|delta>-update.zip."
        )
    current_version = str(args.current_version or "").strip() or resolve_installed_version(app_dir) or None
    restart_cmd = parse_restart_command(args.restart_cmd_json) if args.restart_cmd_json else []
    LOGGER.info(
        "Resolved updater launch context source=%s app_dir=%s current_version=%s",
        source.kind,
        app_dir,
        current_version or "unknown",
    )
    return LaunchContext(
        source=source,
        app_dir=app_dir,
        current_version=current_version,
        restart_cmd=restart_cmd,
    )


def build_confirmation_text(context: LaunchContext, manifest: UpdateManifest) -> str:
    text = format_update_confirmation_text(manifest, context.current_version)
    return f"{text}\n\nПапка установки:\n{context.app_dir}\n\nИсточник:\n{context.source.kind}"


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_argument_parser()
    args = parser.parse_args(argv)
    if is_frozen_x86():
        LOGGER.warning("Blocked manual updater launch for frozen x86 build")
        show_update_message("EndoHelper update", UPDATE_DISABLED_X86_MESSAGE)
        return 1
    downloaded = bool(args.wait_pid and args.expected_sha256)
    try:
        prepared_args = prepare_launch_args(args)
        if prepared_args is None:
            return 0
        context = resolve_launch_context(prepared_args)
    except Exception as exc:
        LOGGER.exception("Failed to resolve updater launch context")
        show_update_message("EndoHelper update", str(exc))
        return 1

    if is_protected_install_path(context.app_dir):
        LOGGER.error("Blocked update for protected install path app_dir=%s", context.app_dir)
        show_update_message(
            "EndoHelper update",
            "Автообновление заблокировано: программа установлена в защищённый каталог. "
            "Для Windows 7 используйте папку вне Program Files.",
        )
        return 1

    try:
        workspace = ensure_update_workspace()
        bundle_path = materialize_update_source(context.source, workspace)
    except Exception as exc:
        LOGGER.exception("Failed to materialize update source")
        show_update_message("EndoHelper update", f"Не удалось подготовить пакет обновления: {exc}")
        return 1

    try:
        manifest = load_bundle_manifest(bundle_path)
    except Exception as exc:
        LOGGER.exception("Failed to read update manifest")
        show_update_message("EndoHelper update", f"Не удалось прочитать пакет обновления: {exc}")
        return 1

    confirmation_text = build_confirmation_text(context, manifest)
    if not downloaded and not ask_update_confirmation("EndoHelper update", confirmation_text):
        LOGGER.info(
            "Update canceled by user current_version=%s target_version=%s source=%s",
            context.current_version or "unknown",
            manifest.target_version,
            context.source.kind,
        )
        if context.restart_cmd and os.path.abspath(bundle_path).startswith(
            os.path.join(workspace.root, "deferred", "")
        ):
            restart_application(context.restart_cmd, context.app_dir)
        return 0

    try:
        apply_options = {}
        if downloaded:
            wait_for_application_exit(args.wait_pid)
            apply_options["expected_sha256"] = args.expected_sha256
        result = apply_update_bundle(
            bundle_path,
            context.app_dir,
            current_version=context.current_version,
            **apply_options,
        )
        LOGGER.info(
            "Applied update bundle target_version=%s files=%s removed=%s archive=%s source=%s",
            result.manifest.target_version,
            len(result.applied_files),
            len(result.removed_files),
            result.bundle_archive_path,
            context.source.kind,
        )
    except Exception as exc:
        LOGGER.exception("Failed to apply update bundle")
        show_update_message("EndoHelper update", f"Не удалось применить обновление: {exc}")
        return 1

    show_update_message("EndoHelper update", f"Обновление успешно установлено: {result.manifest.target_version}")
    if context.restart_cmd:
        restart_application(context.restart_cmd, context.app_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

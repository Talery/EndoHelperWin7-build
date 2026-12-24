from __future__ import annotations

import os
import subprocess
import sys
from contextlib import suppress
from tkinter import messagebox

from endohelper.core.services import compact_update, update_service
from endohelper.core.services.online_update import (
    AvailablePatch,
    AvailableUpdate,
    OnlineUpdateError,
    check_for_patch,
    download_patch,
)

def _start_job(app, name, target, complete) -> None:
    app._online_update_running = True

    def _done(result):
        app._online_update_running = False
        complete(result)

    def _error(exc):
        app._online_update_running = False
        message = str(exc) if isinstance(exc, OnlineUpdateError) else "Не удалось завершить обновление."
        messagebox.showerror("Обновления", message, parent=app)

    worker = app.services.update_worker
    worker.start()
    worker.submit(name, target, _done, _error)


def _apply_download(app, app_dir: str, patch: AvailablePatch, bundle_path: str) -> None:
    if getattr(app, "_busy_op_name", None):
        with suppress(OSError):
            os.remove(bundle_path)
        messagebox.showinfo("Обновления", "Завершите работу с документом и повторите обновление.", parent=app)
        return
    if not messagebox.askyesno(
        "Обновления",
        f"Патч {patch.base_version} → {patch.target_version} проверен.\n"
        "Установить его и перезапустить Эндохелпер?\nСначала сохраните открытый протокол.",
        default="no",
        parent=app,
    ):
        with suppress(OSError):
            os.remove(bundle_path)
        return
    command = update_service.build_updater_command(bundle_path, app_dir, patch.base_version)
    if not command:
        with suppress(OSError):
            os.remove(bundle_path)
        messagebox.showerror("Обновления", "Установщик обновлений не найден.", parent=app)
        return
    command += ["--wait-pid", str(os.getpid()), "--expected-sha256", patch.digest]
    try:
        subprocess.Popen(
            command, cwd=app_dir, close_fds=True, env=update_service.updater_child_environment(),
        )
    except OSError:
        with suppress(OSError):
            os.remove(bundle_path)
        messagebox.showerror("Обновления", "Не удалось запустить установщик обновлений.", parent=app)
        return
    app._on_close()


def check_for_online_updates(app) -> None:
    if getattr(app, "_online_update_running", False):
        messagebox.showinfo("Обновления", "Проверка или загрузка уже выполняется.", parent=app)
        return
    if update_service.is_frozen_x86():
        messagebox.showinfo("Обновления", update_service.UPDATE_DISABLED_X86_MESSAGE, parent=app)
        return
    app_dir = update_service.resolve_current_app_dir()
    if (
        not getattr(sys, "frozen", False)
        or not os.path.isfile(os.path.join(app_dir, update_service.UPDATER_EXE_NAME))
        or update_service.is_protected_install_path(app_dir)
    ):
        messagebox.showerror(
            "Обновления",
            "Для обновления распакуйте полный ZIP с установщиком в свою папку вне Program Files.",
            parent=app,
        )
        return
    installed_version = update_service.get_running_app_version()
    compact = compact_update.version(installed_version) is not None
    check = compact_update.check_for_patch if compact else check_for_patch
    download = compact_update.download_patch if compact else download_patch

    def _show_available(result: AvailableUpdate):
        patch = result.patch
        if patch is None:
            if result.latest_version == installed_version:
                message = f"Установлена актуальная версия {installed_version}."
            elif result.latest_version:
                message = (
                    f"Установлена версия {installed_version}. Доступный патч для неё не найден. "
                    f"Последний выпуск: {result.latest_version}."
                )
            else:
                message = "В репозитории пока нет выпусков для обновления."
            messagebox.showinfo("Обновления", message, parent=app)
            return
        if messagebox.askyesno(
            "Обновления",
            f"Доступен патч {patch.base_version} → {patch.target_version} ({patch.size / 1024**2:.1f} МБ). Скачать?",
            parent=app,
        ):
            app.log_info("Загружаю патч Эндохелпера…")
            _start_job(
                app,
                "download_update",
                lambda: download(patch),
                lambda path: _apply_download(app, app_dir, patch, path),
            )

    app.log_info("Проверяю тестовые обновления на сервере…" if compact else "Проверяю обновления Эндохелпера…")
    _start_job(app, "check_updates", lambda: check(installed_version), _show_available)

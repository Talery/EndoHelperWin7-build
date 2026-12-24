"""Упаковка полной Compact и прямых патчей с одной или нескольких версий."""
import argparse
import shutil
from pathlib import Path
import tempfile
from typing import Dict, Sequence, Tuple
import zipfile

from endohelper import __version__
from endohelper.core.services import compact_update as client, update_service as service
from scripts import win7_spec_support

# В этих двух CI-архивах не было ярлыка классического режима.
RAW_BUILDS = {
    "2.1.6-compact-test6": "879ce7d8b7034eb064c4effb257c98f129236b535f6f92fd15f3c851fcbadfce",
    "2.1.6-compact-test7": "3bab6c5b9b70119238a48c76d44da9c2b5fae7365757d7898fda96fc29869b2a",
}


def _unpack(path: Path, dest: Path, version: str, local: bool) -> None:
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        if not {"EndoHelper.exe", "EndoHelperUpdater.exe"} <= names:
            raise ValueError("Нужен дистрибутив Compact")
        for exe in ("EndoHelper.exe", "EndoHelperUpdater.exe"):
            with z.open(exe) as stream:
                try:
                    win7_spec_support.verify_pe_stream(stream, exe, "x64")
                except RuntimeError as exc:
                    raise ValueError(f"Архив не является сборкой Compact x64: {exe}") from exc
        if "Классический вид.cmd" not in names and (
            service.compute_file_sha256(str(path)) != RAW_BUILDS.get(version)
        ):
            raise ValueError("Неизвестный архив без ярлыка Compact")
        z.extractall(dest)
    if local:
        # Привязка к VPS остаётся на компьютере, вне базовых файлов и дельты.
        (dest / client.SERVER_FILE).unlink(missing_ok=True)


def _verify_delta(
    delta: Path,
    base_dir: Path,
    base_version: str,
    expected: Dict[str, service.UpdateFileEntry],
    workspace: service.UpdateWorkspace,
    work: Path,
) -> None:
    copy = shutil.copyfile(delta, work / delta.name)
    service.apply_update_bundle(
        str(copy),
        str(base_dir),
        current_version=base_version,
        workspace=workspace,
        expected_sha256=service.compute_file_sha256(str(delta)),
    )
    if service.collect_bundle_file_entries(str(base_dir)) != expected:
        raise ValueError("Результат установки отличается от сборки")


def package(
    previous: Path,
    previous_version: str,
    build: Path,
    config: Path,
    output: Path,
    notes: str,
    *,
    also_from: Sequence[Tuple[str, Path]] = (),
) -> None:
    """Собрать и применить каждый патч на чистой копии до выдачи файлов."""
    target = __version__
    target_key = client.version(target)
    if not target_key:
        raise ValueError("Нужна версия Compact")
    local = config == Path("-")
    if also_from and not local:
        raise ValueError("Дополнительные базы допустимы только для отдельной настройки VPS")
    if not local:
        client.server_config(config)

    bases = [(previous_version, previous), *also_from]
    if len({version for version, _ in bases}) != len(bases):
        raise ValueError("Повторяющаяся базовая версия")
    if also_from and len({path.resolve() for _, path in bases}) != len(bases):
        raise ValueError("Один архив указан для нескольких базовых версий")
    for version, path in bases:
        if version == "2.1.6" and not also_from:
            if service.compute_file_sha256(str(path)) != (
                "d9d0a03a2a3e63a709ee10ce2863c877829a1a358441f155e126c5f2c80fa847"
            ):
                raise ValueError("Базовый архив не совпадает с TEST 4")
            continue
        key = client.version(version)
        if not key or key >= target_key or (also_from and key < (2, 1, 6, 5)):
            raise ValueError("Неверная базовая версия")

    names = [f"EndoHelper-{target}-Win7-x64.zip"] + [
        f"EndoHelper-{version}-to-{target}-delta-update.zip" for version, _ in bases
    ]
    if also_from and any((output / name).exists() for name in names):
        raise ValueError("Одноимённый выходной архив уже существует")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work, tempfile.TemporaryDirectory(dir=output) as staging:
        work_dir, stage_dir = Path(work), Path(staging)
        new = work_dir / "new"
        _unpack(build, new, target, local)
        if not (new / "Классический вид.cmd").exists():
            shutil.copyfile(Path(__file__).with_name("compact_classic.cmd"), new / "Классический вид.cmd")
        if not local:
            (new / client.SERVER_FILE).write_bytes(config.read_bytes())
        full = stage_dir / names[0]
        with zipfile.ZipFile(full, "w", zipfile.ZIP_DEFLATED) as z:
            for path in sorted(new.rglob("*")):
                if path.is_file():
                    z.write(path, path.relative_to(new).as_posix())
        workspace = service.ensure_update_workspace(root_dir=str(work_dir / "verification"))
        expected = service.collect_bundle_file_entries(str(new))
        for (base_version, archive), name in zip(bases, names[1:]):
            # На диске одновременно находятся только цель и одна старая сборка.
            with tempfile.TemporaryDirectory(dir=work_dir) as base:
                base_dir = Path(base)
                _unpack(archive, base_dir, base_version, local)
                bundle, manifest = service.build_update_bundle(
                    str(new), str(stage_dir), target_version=target, base_dir=base,
                    base_version=base_version, changelog=notes,
                )
                delta = Path(bundle).replace(stage_dir / name)
                _verify_delta(delta, base_dir, base_version, expected, workspace, work_dir)
                print("OK", base_version, "->", manifest.target_version)
        for name in names:
            path = stage_dir / name
            dest = output / path.name
            path.replace(dest)
            print(dest, dest.stat().st_size, service.compute_file_sha256(str(dest)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("previous_version")
    parser.add_argument("build", type=Path)
    parser.add_argument("config", type=Path, help="compact-server.json или - для отдельной настройки VPS")
    parser.add_argument("output", type=Path)
    parser.add_argument("notes")
    parser.add_argument(
        "--also-from", action="append", nargs=2, metavar=("VERSION", "ZIP"), default=[],
        help="Ещё одна версия Compact и её архив для прямого патча. Можно указать несколько раз.",
    )
    args = parser.parse_args()
    package(
        args.previous,
        args.previous_version,
        args.build,
        args.config,
        args.output,
        args.notes,
        also_from=[(version, Path(path)) for version, path in args.also_from],
    )

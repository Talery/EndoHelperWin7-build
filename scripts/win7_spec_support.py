"""Use the Windows SDK redistributable matching the Python architecture."""

import filecmp
import os
import struct
import sys
import zipfile
from pathlib import Path
from typing import BinaryIO, Dict, Iterable, List, Optional, Tuple

Entry = Tuple[str, str, str]
_CRT_GROUPS = (
    "conio convert environment filesystem heap locale math multibyte private "
    "process runtime stdio string time utility"
).split()
_REQUIRED = {"ucrtbase.dll"} | {
    f"api-ms-win-crt-{group}-l1-1-0.dll" for group in _CRT_GROUPS
}
_MACHINE_BYTES = {"x86": b"\x4c\x01", "x64": b"\x64\x86"}
_MACHINE_LABELS = {"x86": "I386", "x64": "AMD64"}
_PE_EXTENSIONS = {".exe", ".dll", ".pyd"}
_EXES = ("EndoHelper.exe", "EndoHelperUpdater.exe")


def interpreter_arch() -> str:
    return "x64" if struct.calcsize("P") == 8 else "x86"


def _arch_name(arch: Optional[str]) -> str:
    value = arch or interpreter_arch()
    if value not in _MACHINE_BYTES:
        raise RuntimeError(f"Unsupported architecture: {value}")
    return value


def sdk_path(arch: Optional[str] = None) -> Path:
    arch = _arch_name(arch)
    base = os.environ.get("ProgramFiles(x86)") or os.environ.get("ProgramFiles")
    if not base:
        raise RuntimeError("Windows Program Files directory is not defined")
    kits = Path(base) / "Windows Kits" / "10" / "Redist"
    return kits / "10.0.19041.0" / "ucrt" / "DLLs" / arch


def _check_pe_stream(stream: BinaryIO, label: str, arch: str) -> None:
    stream.seek(0)
    header = stream.read(64)
    if len(header) != 64 or header[:2] != b"MZ":
        raise RuntimeError(f"Invalid PE file: {label}")
    offset = struct.unpack_from("<I", header, 60)[0]
    stream.seek(offset)
    pe_header = stream.read(6)
    if len(pe_header) != 6 or pe_header[:4] != b"PE\0\0":
        raise RuntimeError(f"Invalid PE file: {label}")
    if pe_header[4:6] != _MACHINE_BYTES[arch]:
        raise RuntimeError(
            f"Expected {arch} ({_MACHINE_LABELS[arch]}) PE file: {label}"
        )


def verify_pe_stream(stream: BinaryIO, label: str, arch: Optional[str] = None) -> None:
    _check_pe_stream(stream, label, _arch_name(arch))


def _check_pe_path(path: Path, arch: str) -> None:
    with path.open("rb") as stream:
        _check_pe_stream(stream, str(path), arch)


def sdk_files(folder: Path, arch: Optional[str] = None) -> Dict[str, Path]:
    arch = _arch_name(arch)
    folder = Path(folder)
    files = {path.name.lower(): path for path in folder.glob("*.dll")}
    missing = _REQUIRED - files.keys()
    if missing:
        raise RuntimeError(f"Incomplete Windows SDK UCRT in {folder}: {sorted(missing)}")
    for name, path in files.items():
        if name != "ucrtbase.dll" and not name.startswith("api-ms-win-"):
            raise RuntimeError(f"Unexpected UCRT file: {path}")
        _check_pe_path(path, arch)
    return files


def without_host_ucrt(entries: Iterable[Entry]) -> List[Entry]:
    result = []
    for entry in entries:
        name = Path(entry[0]).name.lower()
        if name != "ucrtbase.dll" and not name.startswith("api-ms-win-"):
            result.append(entry)
    return result


def with_sdk_ucrt(entries: Iterable[Entry], arch: Optional[str] = None) -> List[Entry]:
    arch = _arch_name(arch)
    binaries = without_host_ucrt(entries)
    binaries.extend(
        (name, str(path), "BINARY")
        for name, path in sorted(sdk_files(sdk_path(arch), arch).items())
    )
    return binaries


def verify_dist(folder: Path, arch: Optional[str] = None) -> None:
    arch = _arch_name(arch)
    folder = Path(folder)
    if not folder.is_dir():
        raise RuntimeError(f"Distribution folder not found: {folder}")
    files = sdk_files(sdk_path(arch), arch)
    root_files = {path.name.lower(): path for path in folder.iterdir() if path.is_file()}
    for name in _EXES:
        if name.lower() not in root_files:
            raise RuntimeError(f"Missing required file in distribution root: {name}")

    pe_count = 0
    for path in sorted(folder.rglob("*")):
        if not path.is_file():
            continue
        lower = path.name.lower()
        if path.suffix.lower() in _PE_EXTENSIONS:
            _check_pe_path(path, arch)
            pe_count += 1
        if lower == "ucrtbase.dll" or lower.startswith("api-ms-win-"):
            if path.parent != folder or lower not in files:
                raise RuntimeError(f"Unexpected UCRT file location: {path}")

    for name, source in files.items():
        target = root_files.get(name)
        if target is None:
            raise RuntimeError(
                f"Missing Windows SDK redistributable in distribution root: {name}"
            )
        if not filecmp.cmp(source, target, shallow=False):
            raise RuntimeError(f"Windows SDK mismatch: {name}")
    print(
        f"Verified both {arch} EXEs, {pe_count} PE binaries and "
        f"{len(files)} SDK redistributables in {folder}"
    )


def verify_archive(path: Path, arch: Optional[str] = None) -> None:
    arch = _arch_name(arch)
    files = sdk_files(sdk_path(arch), arch)
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        members = {}
        for item in infos:
            key = item.filename.replace("\\", "/").lower()
            if key in members:
                raise RuntimeError("Duplicate ZIP entries")
            members[key] = item
        root = {
            key: item for key, item in members.items() if "/" not in key
        }
        for name in _EXES:
            item = root.get(name.lower())
            if item is None or item.is_dir() or not item.file_size:
                raise RuntimeError(f"Missing or empty file in ZIP root: {name}")

        pe_count = 0
        for key, item in sorted(members.items()):
            if item.is_dir():
                continue
            if Path(key).suffix.lower() in _PE_EXTENSIONS:
                with archive.open(item) as stream:
                    _check_pe_stream(stream, item.filename, arch)
                pe_count += 1
            base = key.rsplit("/", 1)[-1]
            if base == "ucrtbase.dll" or base.startswith("api-ms-win-"):
                if "/" in key or base not in files:
                    raise RuntimeError(
                        f"Unexpected UCRT file location in ZIP: {item.filename}"
                    )

        for name, source in files.items():
            item = root.get(name)
            if item is None or item.is_dir() or not item.file_size:
                raise RuntimeError(
                    f"Missing or empty Windows SDK redistributable in ZIP root: {name}"
                )
            if archive.read(item) != source.read_bytes():
                raise RuntimeError(f"Windows SDK mismatch in ZIP: {name}")
        corrupt = archive.testzip()
        if corrupt is not None:
            raise RuntimeError(f"Invalid ZIP entry: {corrupt}")
    print(
        f"Verified both {arch} EXEs, {pe_count} PE binaries and "
        f"{len(files)} SDK redistributables in {path}"
    )


if __name__ == "__main__":
    target = Path(sys.argv[1])
    if target.suffix.lower() == ".zip":
        verify_archive(target)
    else:
        verify_dist(target)

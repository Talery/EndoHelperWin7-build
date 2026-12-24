import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from scripts import win7_spec_support as runtime

MACHINES = {"x64": b"\x64\x86", "x86": b"\x4c\x01"}


def pe_bytes(arch):
    return b"MZ" + bytes(58) + b"\x40\0\0\0PE\0\0" + MACHINES[arch]


def write_sdk(folder, arch):
    folder.mkdir(parents=True, exist_ok=True)
    for name in runtime._REQUIRED:
        (folder / name).write_bytes(pe_bytes(arch))


def write_dist(folder, arch):
    folder.mkdir(parents=True, exist_ok=True)
    for name in runtime._REQUIRED:
        (folder / name).write_bytes(pe_bytes(arch))
    (folder / "EndoHelper.exe").write_bytes(pe_bytes(arch))
    (folder / "EndoHelperUpdater.exe").write_bytes(pe_bytes(arch))
    (folder / "python38.dll").write_bytes(pe_bytes(arch))
    (folder / "_internal").mkdir()
    (folder / "_internal" / "extension.pyd").write_bytes(pe_bytes(arch))


def archive_entries(arch, sdk):
    entries = {
        "EndoHelper.exe": pe_bytes(arch),
        "EndoHelperUpdater.exe": pe_bytes(arch),
        "python38.dll": pe_bytes(arch),
        "_internal/extension.pyd": pe_bytes(arch),
    }
    for name in runtime._REQUIRED:
        entries[name] = (sdk / name).read_bytes()
    return entries


def write_archive(path, entries):
    with zipfile.ZipFile(path, "w") as bundle:
        for name, data in entries.items():
            bundle.writestr(name, data)


class Win7RuntimeTest(unittest.TestCase):
    def test_sdk_path_uses_interpreter_architecture(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            x64 = root / "Windows Kits" / "10" / "Redist" / "10.0.19041.0" / "ucrt" / "DLLs" / "x64"
            x86 = root / "Windows Kits" / "10" / "Redist" / "10.0.19041.0" / "ucrt" / "DLLs" / "x86"
            x64.mkdir(parents=True)
            x86.mkdir(parents=True)
            with patch.dict(os.environ, {"ProgramFiles(x86)": str(root)}):
                with patch.object(runtime, "interpreter_arch", return_value="x64"):
                    self.assertEqual(runtime.sdk_path(), x64)
                with patch.object(runtime, "interpreter_arch", return_value="x86"):
                    self.assertEqual(runtime.sdk_path(), x86)

    def test_require_complete_sdk_and_replace_host_libraries(self):
        for arch, wrong in (("x64", "x86"), ("x86", "x64")):
            with self.subTest(arch=arch), tempfile.TemporaryDirectory() as work:
                folder = Path(work)
                expected_error = "AMD64" if arch == "x64" else "I386"
                with patch.object(runtime, "sdk_path", return_value=folder), patch.object(
                    runtime, "interpreter_arch", return_value=arch
                ):
                    with self.assertRaisesRegex(RuntimeError, "api-ms-win-crt-runtime"):
                        runtime.with_sdk_ucrt([])
                    for name in runtime._REQUIRED:
                        (folder / name).write_bytes(pe_bytes(arch))
                    keep = ("python38.dll", "python", "BINARY")
                    entries = runtime.with_sdk_ucrt([keep, ("ucrtbase.dll", "host", "BINARY")])
                    self.assertEqual(len(entries), len(runtime._REQUIRED) + 1)
                    self.assertIn(keep, entries)
                    self.assertIn(("ucrtbase.dll", str(folder / "ucrtbase.dll"), "BINARY"), entries)
                    (folder / "ucrtbase.dll").write_bytes(pe_bytes(wrong))
                    with self.assertRaisesRegex(RuntimeError, expected_error):
                        runtime.with_sdk_ucrt([])

    def test_dist_verification_checks_exes_dlls_pyds_and_sdk_ucrt(self):
        for arch in ("x64", "x86"):
            with self.subTest(arch=arch), tempfile.TemporaryDirectory() as work:
                root = Path(work)
                sdk = root / "sdk"
                dist = root / "dist"
                write_sdk(sdk, arch)
                write_dist(dist, arch)
                with patch.object(runtime, "sdk_path", return_value=sdk), patch.object(
                    runtime, "interpreter_arch", return_value=arch
                ):
                    runtime.verify_dist(dist)

                    wrong = "x86" if arch == "x64" else "x64"
                    for relative in ("EndoHelper.exe", "EndoHelperUpdater.exe", "python38.dll", "_internal/extension.pyd"):
                        original = (dist / relative).read_bytes()
                        (dist / relative).write_bytes(pe_bytes(wrong))
                        with self.assertRaisesRegex(RuntimeError, "PE"):
                            runtime.verify_dist(dist)
                        (dist / relative).write_bytes(original)

                    (dist / "EndoHelperUpdater.exe").unlink()
                    with self.assertRaisesRegex(RuntimeError, "EndoHelperUpdater.exe"):
                        runtime.verify_dist(dist)
                    (dist / "EndoHelperUpdater.exe").write_bytes(pe_bytes(arch))

                    (dist / "ucrtbase.dll").write_bytes(pe_bytes(arch) + b"wrong")
                    with self.assertRaisesRegex(RuntimeError, "Windows SDK mismatch"):
                        runtime.verify_dist(dist)

    def test_archive_verification_checks_both_exes_pe_machine_and_sdk_ucrt(self):
        for arch in ("x64", "x86"):
            with self.subTest(arch=arch), tempfile.TemporaryDirectory() as work:
                root = Path(work)
                sdk = root / "sdk"
                write_sdk(sdk, arch)
                archive = root / "release.zip"
                entries = archive_entries(arch, sdk)
                with patch.object(runtime, "sdk_path", return_value=sdk), patch.object(
                    runtime, "interpreter_arch", return_value=arch
                ):
                    write_archive(archive, entries)
                    runtime.verify_archive(archive)

                    wrong = "x86" if arch == "x64" else "x64"
                    for name in ("EndoHelper.exe", "EndoHelperUpdater.exe", "python38.dll", "_internal/extension.pyd"):
                        broken = dict(entries)
                        broken[name] = pe_bytes(wrong)
                        write_archive(archive, broken)
                        with self.assertRaisesRegex(RuntimeError, "PE"):
                            runtime.verify_archive(archive)

                    broken = dict(entries)
                    broken["ucrtbase.dll"] = b"wrong"
                    write_archive(archive, broken)
                    with self.assertRaises(RuntimeError):
                        runtime.verify_archive(archive)

                    broken = dict(entries)
                    del broken["ucrtbase.dll"]
                    broken["sub/ucrtbase.dll"] = entries["ucrtbase.dll"]
                    write_archive(archive, broken)
                    with self.assertRaises(RuntimeError):
                        runtime.verify_archive(archive)

                    broken = dict(entries)
                    del broken["EndoHelperUpdater.exe"]
                    write_archive(archive, broken)
                    with self.assertRaisesRegex(RuntimeError, "EndoHelperUpdater.exe"):
                        runtime.verify_archive(archive)

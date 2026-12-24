import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from endohelper.core.services import compact_update as client, online_update, update_service
from scripts import compact_mirror as mirror
from scripts import package_compact


BASE = "2.1.6-compact-test5"
NEXT = "2.1.6-compact-test6"


def pe(arch="x64", marker=b""):
    machine = {"x64": b"\x64\x86", "x86": b"\x4c\x01"}[arch]
    return b"MZ" + bytes(58) + b"\x40\0\0\0PE\0\0" + machine + marker


def release(target, base, data=b"patch"):
    return {"draft": False, "prerelease": True, "tag_name": "v" + target,
            "assets": [{"name": f"EndoHelper-{base}-to-{target}-delta-update.zip",
                        "state": "uploaded", "size": len(data),
                        "digest": "sha256:" + hashlib.sha256(data).hexdigest()}]}


def fake_fetch(releases, data=b"patch"):
    return patch.object(mirror, "fetch", side_effect=lambda url: io.BytesIO(
        json.dumps(releases).encode() if url == mirror.API else data))


class CompactChannelTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.index = self.root / "index.json"

    def test_local_publication_preserves_server_binding_on_install(self):
        source, public = self.root / "patches", self.root / "public"
        source.mkdir()
        public.mkdir()
        previous, build = self.root / "old.zip", self.root / "new.zip"
        for path in (previous, build):
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("EndoHelper.exe", pe("x64", path.name.encode()))
                archive.writestr("EndoHelperUpdater.exe", pe("x64", b"updater"))
                archive.writestr("Классический вид.cmd", "start")
                archive.writestr(client.SERVER_FILE, path.name)
        with patch.object(package_compact, "__version__", NEXT):
            package_compact.package(previous, BASE, build, Path("-"), self.root, "Тест")
        delta = next(self.root.glob("*-delta-update.zip"))
        delta = delta.rename(source / delta.name)
        with patch.object(mirror, "fetch", side_effect=AssertionError("unexpected network")):
            mirror.sync_local(public, source, NEXT)
            mirror.sync_local(public, source, NEXT)
        installed = self.root / "app"
        with zipfile.ZipFile(previous) as archive:
            archive.extractall(installed)
        (installed / client.SERVER_FILE).write_bytes(b"custom")
        index = json.loads((public / "index.json").read_bytes())
        found = client.select_patch(BASE, index).patch
        self.assertEqual(found.digest, mirror.checksum(delta))
        workspace = update_service.ensure_update_workspace(root_dir=str(self.root / "work"))
        update_service.apply_update_bundle(str(public / delta.name), str(installed),
                                           current_version=BASE, workspace=workspace,
                                           expected_sha256=found.digest)
        self.assertEqual((installed / client.SERVER_FILE).read_bytes(), b"custom")
        self.assertEqual((installed / "EndoHelper.exe").read_bytes(), pe("x64", b"new.zip"))
        self.assertIsNone(client.select_patch(NEXT, index).patch)

    def test_local_source_rejects_wrong_channel_and_bad_payload_before_index_change(self):
        source = self.root / "patches"
        source.mkdir()
        mirror.sync_local(self.root, source, NEXT)
        before = self.index.read_bytes()
        invalid = source / "EndoHelper-2.1.5-to-2.1.6-delta-update.zip"
        invalid.write_bytes(b"unexpected")
        with self.assertRaises(ValueError):
            mirror.sync_local(self.root, source, NEXT)
        invalid.unlink()
        delta = source / f"EndoHelper-{BASE}-to-{NEXT}-delta-update.zip"
        entry = {"path": "EndoHelper.exe", "size": 1, "sha256": "0" * 64}
        manifest = {"product": "EndoHelperWin7", "package_type": "delta", "build_id": "test",
                    "base_version": BASE, "target_version": NEXT, "base_files": [entry],
                    "files": [entry]}
        with zipfile.ZipFile(delta, "w") as archive:
            archive.writestr("manifest.json", json.dumps(manifest))
            archive.writestr("payload/EndoHelper.exe", b"x")
        with self.assertRaisesRegex(ValueError, "Повреждён"):
            mirror.sync_local(self.root, source, NEXT)
        self.assertEqual(self.index.read_bytes(), before)
        self.assertFalse((self.root / delta.name).exists())

    def test_isolated_channel_and_numeric_order(self):
        later = "2.1.6-compact-test10"
        rows = [release(NEXT, BASE), release(later, BASE), release("2.1.7", BASE),
                release("2.1.6-compact-test11", NEXT),
                dict(release("2.1.6-compact-test12", BASE), draft=True),
                dict(release("2.1.6-compact-test13", BASE), prerelease=False)]
        with fake_fetch(rows):
            mirror.sync(self.root)
        index = json.loads(self.index.read_bytes())
        self.assertEqual(len(index["releases"]), 3)
        result = client.select_patch(BASE, index)
        self.assertEqual(result.patch.target_version, later)
        self.assertEqual(result.latest_version, "2.1.6-compact-test11")
        self.assertIsNone(client.select_patch(later, index).patch)
        with self.assertRaises(online_update.OnlineUpdateError):
            client.select_patch("2.1.6", index)
        with self.assertRaises(online_update.OnlineUpdateError):
            client.select_patch(BASE, dict(index, channel="stable"))

    def test_bad_release_preserves_previous_index(self):
        self.index.write_bytes(b"old")
        with fake_fetch([release(NEXT, BASE)], b"wrong"), self.assertRaises(ValueError):
            mirror.sync(self.root)
        self.assertEqual(self.index.read_bytes(), b"old")
        self.assertEqual(list(self.root.iterdir()), [self.index])

    def test_no_external_download_or_rollback(self):
        for target in [BASE, "../../evil", "2.1.6-compact-test4", "2.1.7"]:
            with self.assertRaises(online_update.OnlineUpdateError):
                client.download_patch(online_update.AvailablePatch(BASE, target, 4, "0" * 64))
        with self.assertRaises(online_update.OnlineUpdateError):
            client.server_config(self.index)

    def test_mirror_to_verified_install_and_corrupt_download(self):
        old = self.root / "old"
        new = self.root / "new"
        public = self.root / "public"
        for folder in (old, new, public):
            folder.mkdir()
        (old / "EndoHelper.exe").write_bytes(b"original")
        (new / "EndoHelper.exe").write_bytes(b"changed")
        (old / "profiles").mkdir()
        settings = old / "profiles" / "settings.json"
        settings.write_bytes(b"custom")
        bundle, _ = update_service.build_update_bundle(
            str(new), str(self.root), target_version=NEXT, base_dir=str(old), base_version=BASE)
        data = Path(bundle).read_bytes()
        with fake_fetch([release(NEXT, BASE, data)], data):
            mirror.sync(public)
        workspace = update_service.ensure_update_workspace(root_dir=str(self.root / "work"))
        with patch.object(client, "_request", side_effect=lambda name: (public / name).open("rb")), \
                patch.object(online_update, "ensure_update_workspace", return_value=workspace):
            found = client.check_for_patch(BASE).patch
            path = client.download_patch(found)
            update_service.apply_update_bundle(path, str(old), current_version=BASE,
                                               workspace=workspace, expected_sha256=found.digest)
            self.assertEqual((old / "EndoHelper.exe").read_bytes(), b"changed")
            self.assertEqual(settings.read_bytes(), b"custom")
            next(public.glob("*.zip")).write_bytes(b"bad")
            with self.assertRaises(online_update.OnlineUpdateError):
                client.download_patch(found)
        self.assertFalse(list((self.root / "work" / "downloads").iterdir()))


class CompactPackageTests(unittest.TestCase):
    BASE5 = "2.1.6-compact-test5"
    BASE6 = "2.1.6-compact-test6"
    TARGET = "2.1.6-compact-test13"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    @staticmethod
    def archive(path, files):
        with zipfile.ZipFile(path, "w") as z:
            for name, data in files.items():
                z.writestr(name, data)

    def sources(self):
        common = {"EndoHelperUpdater.exe": pe("x64", b"updater"),
                  "Классический вид.cmd": b"start",
                  "profiles/doctor.json": b"profile", client.SERVER_FILE: b"server",
                  "legacy.dll": b"old-dll", "keep.txt": b"same"}
        old5, old6, build = self.root / "old5.zip", self.root / "old6.zip", self.root / "build.zip"
        self.archive(old5, {**common, "EndoHelper.exe": pe("x64", b"old-exe-5")})
        self.archive(old6, {**common, "EndoHelper.exe": pe("x64", b"old-exe-6")})
        self.archive(build, {"EndoHelper.exe": pe("x64", b"new-exe"),
                             "EndoHelperUpdater.exe": pe("x64", b"new-updater"),
                             "Классический вид.cmd": b"start", "new.dll": b"new-dll",
                             "keep.txt": b"same", "profiles/doctor.json": b"new-profile",
                             client.SERVER_FILE: b"new-server"})
        return old5, old6, build

    def package(self, old5, build, output, **kwargs):
        with patch.object(package_compact, "__version__", self.TARGET):
            package_compact.package(old5, self.BASE5, build, Path("-"), output, "Тест", **kwargs)

    def test_direct_patch_and_index_competition(self):
        old5, old6, build = self.sources()
        output = self.root / "output"
        self.package(old5, build, output, also_from=[(self.BASE6, old6)])
        full = output / f"EndoHelper-{self.TARGET}-Win7-x64.zip"
        delta5 = output / f"EndoHelper-{self.BASE5}-to-{self.TARGET}-delta-update.zip"
        delta6 = output / f"EndoHelper-{self.BASE6}-to-{self.TARGET}-delta-update.zip"
        self.assertEqual(sorted(p.name for p in output.glob("*.zip")),
                         sorted([full.name, delta5.name, delta6.name]))
        with zipfile.ZipFile(full) as z:
            self.assertEqual(z.read("EndoHelper.exe"), pe("x64", b"new-exe"))
            self.assertEqual(z.read("EndoHelperUpdater.exe"), pe("x64", b"new-updater"))
            self.assertIn("new.dll", z.namelist())
            self.assertNotIn("legacy.dll", z.namelist())
        for base, zip_path, delta in ((self.BASE5, old5, delta5), (self.BASE6, old6, delta6)):
            installed = self.root / f"installed-{base}"
            with zipfile.ZipFile(zip_path) as z:
                z.extractall(installed)
            bundle = self.root / f"apply-{base}.zip"
            bundle.write_bytes(delta.read_bytes())
            workspace = update_service.ensure_update_workspace(root_dir=str(self.root / f"work-{base}"))
            update_service.apply_update_bundle(
                str(bundle), str(installed), current_version=base, workspace=workspace,
                expected_sha256=update_service.compute_file_sha256(str(delta)))
            self.assertEqual((installed / "EndoHelper.exe").read_bytes(), pe("x64", b"new-exe"))
            self.assertFalse((installed / "legacy.dll").exists())
            self.assertEqual((installed / "new.dll").read_bytes(), b"new-dll")
            self.assertEqual((installed / "profiles/doctor.json").read_bytes(), b"profile")
            self.assertEqual((installed / client.SERVER_FILE).read_bytes(), b"server")
            self.assertEqual((installed / "EndoHelperUpdater.exe").read_bytes(), pe("x64", b"updater"))
        old_output = self.root / "old-output"
        with patch.object(package_compact, "__version__", self.BASE6):
            package_compact.package(old5, self.BASE5, old6, Path("-"), old_output, "Старый")
        old_delta = old_output / f"EndoHelper-{self.BASE5}-to-{self.BASE6}-delta-update.zip"
        source, public = self.root / "source", self.root / "public"
        source.mkdir()
        public.mkdir()
        for path in (old_delta, delta5, delta6):
            (source / path.name).write_bytes(path.read_bytes())
        mirror.sync_local(public, source, "2.1.6-compact-test7")
        index = json.loads((public / "index.json").read_bytes())
        found5, found6 = client.select_patch(self.BASE5, index), client.select_patch(self.BASE6, index)
        self.assertEqual(found5.patch.target_version, self.TARGET)
        self.assertEqual(found5.patch.digest, mirror.checksum(delta5))
        self.assertEqual(found6.patch.target_version, self.TARGET)
        self.assertEqual(found6.patch.digest, mirror.checksum(delta6))
        self.assertIsNone(client.select_patch(self.TARGET, index).patch)

    def test_rejects_bad_bases_without_touching_output(self):
        old5, old6, build = self.sources()
        bad = self.root / "bad.zip"
        bad.write_bytes(b"not a zip")
        output = self.root / "output"
        output.mkdir()
        sentinel = output / "unrelated.zip"
        sentinel.write_bytes(b"existing")
        before = {p.name: p.read_bytes() for p in output.iterdir()}
        cases = {
            "same_archive": [(self.BASE6, old5)],
            "duplicate_previous": [(self.BASE5, old5)],
            "old_client": [("2.1.6-compact-test4", old6)],
            "duplicate_extra": [(self.BASE6, old6), (self.BASE6, old5)],
            "target_extra": [(self.TARGET, old6)],
            "stable_extra": [("2.1.6", old6)],
            "invalid_second": [(self.BASE6, bad)],
        }
        for name, extra in cases.items():
            with self.subTest(case=name), self.assertRaises((ValueError, zipfile.BadZipFile)):
                self.package(old5, build, output, also_from=extra)
            self.assertEqual({p.name: p.read_bytes() for p in output.iterdir()}, before)

    def test_rejects_x86_executables_in_base_and_target(self):
        old5, old6, build = self.sources()
        bad_target = self.root / "bad-target.zip"
        self.archive(bad_target, {
            "EndoHelper.exe": pe("x86", b"new-exe"),
            "EndoHelperUpdater.exe": pe("x64", b"new-updater"),
            "Классический вид.cmd": b"start",
        })
        bad_base = self.root / "bad-base.zip"
        self.archive(bad_base, {
            "EndoHelper.exe": pe("x64", b"old-exe-5"),
            "EndoHelperUpdater.exe": pe("x86", b"updater"),
            "Классический вид.cmd": b"start",
        })
        output = self.root / "output"
        cases = (
            (old5, bad_target),
            (bad_base, build),
        )
        for previous, build_path in cases:
            with self.subTest(previous=previous.name, build=build_path.name), \
                    self.assertRaisesRegex(ValueError, "x64"):
                self.package(previous, build_path, output)
            self.assertEqual(list(output.glob("*.zip")) if output.exists() else [], [])

    def test_existing_patch_is_not_replaced(self):
        old5, old6, build = self.sources()
        output = self.root / "output"
        output.mkdir()
        existing = output / f"EndoHelper-{self.BASE6}-to-{self.TARGET}-delta-update.zip"
        existing.write_bytes(b"published")
        with self.assertRaisesRegex(ValueError, "уже существует"):
            self.package(old5, build, output, also_from=[(self.BASE6, old6)])
        self.assertEqual(list(output.iterdir()), [existing])
        self.assertEqual(existing.read_bytes(), b"published")

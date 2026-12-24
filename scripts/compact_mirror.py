"""Каталог Compact на VPS. Источник — локальные патчи или публичные релизы."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
import zipfile
from urllib.request import Request, urlopen

REPO = "Talery/EndoHelper-releases"
API = f"https://api.github.com/repos/{REPO}/releases?per_page=50"
BASE = f"https://github.com/{REPO}/releases/download"
VER = r"(?:0|[1-9][0-9]{0,4})(?:\.(?:0|[1-9][0-9]{0,4})){2}-compact-test[1-9][0-9]{0,4}"
TAG = re.compile("v(" + VER + ")")
PATCH = re.compile(r"EndoHelper-(" + VER + ")-to-(" + VER + r")-delta-update\.zip")
LIMIT = 128 * 1024 * 1024


def fetch(url):
    return urlopen(Request(url, headers={"User-Agent": "EndoHelper-Compact-Mirror"}), timeout=40)


def checksum(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(262144), b""):
            h.update(chunk)
    return h.hexdigest()


def publish(path, response, size, digest):
    if path.exists() and path.stat().st_size == size and checksum(path) == digest:
        return
    h = hashlib.sha256()
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        temp = Path(out.name)
        try:
            with response() as source:
                for chunk in iter(lambda: source.read(262144), b""):
                    if out.tell() + len(chunk) > size:
                        raise ValueError("oversized file")
                    out.write(chunk)
                    h.update(chunk)
            if out.tell() != size or h.hexdigest() != digest:
                raise ValueError("incorrect size or digest")
            out.close()
            temp.chmod(0o644)
            os.replace(temp, path)
        finally:
            out.close()
            temp.unlink(missing_ok=True)


def publish_index(root: Path, index: dict) -> None:
    data = json.dumps(index, sort_keys=True).encode()
    publish(root / "index.json", lambda: io.BytesIO(data), len(data), hashlib.sha256(data).hexdigest())


def version_key(value: str) -> tuple:
    if not re.fullmatch(VER, value):
        raise ValueError("Нужна версия Compact")
    return tuple(map(int, re.findall("[0-9]+", value)))


def check_local_patch(path: Path, base: str, target: str) -> None:
    """Проверить содержимое до публикации. Сервер не распаковывает файлы на диск."""
    if version_key(base) >= version_key(target) or not 0 < path.stat().st_size <= LIMIT:
        raise ValueError("Неверная версия или размер патча")
    with zipfile.ZipFile(path) as archive:
        if archive.getinfo("manifest.json").file_size > 2**21:
            raise ValueError("Слишком большой манифест")
        manifest = json.loads(archive.read("manifest.json"))
        if (not isinstance(manifest, dict) or manifest.get("product") != "EndoHelperWin7"
                or manifest.get("package_type") != "delta" or not manifest.get("build_id")
                or manifest.get("base_version") != base or manifest.get("target_version") != target
                or not manifest.get("base_files")):
            raise ValueError("Манифест не соответствует имени патча")
        files = manifest["files"]
        paths = [entry["path"] for entry in files + manifest["base_files"]] + manifest.get("remove_paths", [])
        if any(name.replace("\\", "/").split("/")[-1].casefold() == "compact-server.json" for name in paths):
            raise ValueError("Для локального канала нужен патч без compact-server.json")
        expected = {"payload/" + entry["path"] for entry in files} | {"manifest.json"}
        if (len(files) + 1 != len(expected) or len(archive.infolist()) != len(expected)
                or set(archive.namelist()) != expected):
            raise ValueError("Состав архива не совпадает с манифестом")
        if sum(item.file_size for item in archive.infolist()) > 512 * 1024**2:
            raise ValueError("Слишком большой объём распакованных файлов")
        for entry in files:
            item = archive.getinfo("payload/" + entry["path"])
            digest = hashlib.sha256()
            with archive.open(item) as src:
                for chunk in iter(lambda: src.read(262144), b""):
                    digest.update(chunk)
            if item.file_size != entry["size"] or digest.hexdigest() != entry["sha256"]:
                raise ValueError("Повреждён файл патча")


def sync_local(root: Path, source: Path, initial: str) -> None:
    """Публиковать только явно переданные администратором патчи, без сети."""
    version_key(initial)
    if not source.is_dir() or source.resolve() == root.resolve():
        raise ValueError("Нужен отдельный каталог исходных патчей")
    releases = {initial: {}}
    for number, path in enumerate(sorted(source.glob("*.zip")), 1):
        match = PATCH.fullmatch(path.name)
        if number > 80 or not match or path.is_symlink() or not path.is_file():
            raise ValueError("Ожидается до 80 дельта-патчей Compact")
        base, target = match.groups()
        size = path.stat().st_size
        if not 0 < size <= LIMIT:
            raise ValueError("Неверный размер патча")
        digest = checksum(path)
        check_local_patch(path, base, target)
        destination = root / path.name
        if destination.exists() and checksum(destination) != digest:
            raise ValueError("Опубликованный патч изменился. Используйте новую версию.")
        if not destination.exists():
            publish(destination, lambda: path.open("rb"), size, digest)
        releases.setdefault(target, {})[base] = {"size": size, "sha256": digest}
    publish_index(root, {"channel": "endohelper-compact-v1", "releases": [
        {"version": target, "patches": patches} for target, patches in releases.items()
    ]})


def sync(root):
    with fetch(API) as response:
        raw = response.read(2**21 + 1)
    if len(raw) > 2**21:
        raise ValueError("release index too large")
    releases = json.loads(raw)
    if not isinstance(releases, list):
        raise ValueError("unexpected GitHub response")
    index = {"channel": "endohelper-compact-v1", "releases": []}
    keep = set()
    for release in releases:
        match = TAG.fullmatch(str(release.get("tag_name")))
        if not match or release.get("draft") is not False or release.get("prerelease") is not True:
            continue
        target = match.group(1)
        patches = {}
        for asset in release["assets"]:
            name = str(asset.get("name"))
            item = PATCH.fullmatch(name)
            if not item or item.group(2) != target or asset.get("state") != "uploaded":
                continue
            digest, size = str(asset.get("digest")), asset.get("size")
            if not re.fullmatch("sha256:[0-9a-f]{64}", digest) or type(size) is not int or not 0 < size <= LIMIT:
                raise ValueError("missing or invalid release checksum")
            if len(keep) >= 80:
                raise ValueError("mirror capacity reached")
            url = f"{BASE}/v{target}/{name}"
            publish(root / name, lambda: fetch(url), size, digest[7:])
            keep.add(name)
            patches[item.group(1)] = {"size": size, "sha256": digest[7:]}
        index["releases"].append({"version": target, "patches": patches})
    if not index["releases"]:
        raise ValueError("no published Compact versions")
    publish_index(root, index)
    for path in root.glob("EndoHelper-*.zip"):
        if PATCH.fullmatch(path.name) and path.name not in keep:
            path.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--local", type=Path)
    parser.add_argument("--initial", default="2.1.6-compact-test7")
    args = parser.parse_args()
    if args.local:
        sync_local(args.root, args.local, args.initial)
    else:
        sync(args.root)

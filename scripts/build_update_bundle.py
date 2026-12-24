from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from endohelper.core.services.update_service import build_update_bundle, read_source_tree_version


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build an EndoHelper update bundle from a dist folder.")
    parser.add_argument("--dist-dir", required=True, help="Path to dist\\EndoHelper")
    parser.add_argument("--output-dir", required=True, help="Directory where the update zip will be written")
    parser.add_argument("--base-dir", default="", help="Optional previous dist directory to build a delta bundle")
    parser.add_argument("--base-version", default="", help="Override base version for delta bundles")
    parser.add_argument("--target-version", default="", help="Override target version")
    parser.add_argument("--changelog-file", default="", help="Optional UTF-8 text file with release notes")
    parser.add_argument("--changelog-text", default="", help="Inline changelog text for the bundle manifest")
    return parser


def resolve_changelog(args: argparse.Namespace) -> str:
    inline_text = str(args.changelog_text or "").strip()
    if inline_text:
        return inline_text

    changelog_file = str(args.changelog_file or "").strip()
    if changelog_file:
        return Path(changelog_file).read_text(encoding="utf-8").strip()

    default_file = PROJECT_ROOT / "update_changelog.txt"
    if default_file.exists():
        return default_file.read_text(encoding="utf-8").strip()
    return ""


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_argument_parser()
    args = parser.parse_args(argv)

    target_version = str(args.target_version or "").strip() or read_source_tree_version(str(PROJECT_ROOT))
    changelog = resolve_changelog(args)
    bundle_path, manifest = build_update_bundle(
        args.dist_dir,
        args.output_dir,
        target_version=target_version,
        changelog=changelog,
        base_dir=str(args.base_dir or "").strip() or None,
        base_version=str(args.base_version or "").strip() or None,
    )

    print(f"manifest.version={manifest.target_version}")
    print(f"manifest.package_type={manifest.package_type}")
    print(f"manifest.changelog_length={len(manifest.changelog)}")
    print(f"bundle={bundle_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

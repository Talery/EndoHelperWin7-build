from __future__ import annotations

from datetime import datetime
import importlib
import os
import sys
import zipfile
from typing import Dict, List, Optional, Sequence


def _bundle_module():
    module_name = "endohelper.core.services.bundle_common"
    module = sys.modules.get(module_name)
    if module is None:
        module = importlib.import_module(module_name)
    return module


def build_bundle_default_filename(profile_id: Optional[str] = None) -> str:
    mod = _bundle_module()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    profile = str(profile_id or "").strip().lower()
    if profile:
        return f"endohelper_{profile}_{stamp}{mod.PROFILE_BUNDLE_EXT}"
    return f"endohelper_profiles_{stamp}{mod.ALL_PROFILES_BUNDLE_EXT}"


def export_profiles_bundle(
    app_dir: str,
    destination_path: str,
    profile_ids: Sequence[str],
    include_doc_templates: bool = False,
):
    mod = _bundle_module()
    selected_profiles = mod._dedupe_profile_ids(profile_ids)
    files: Dict[str, bytes] = {}
    profile_entries: List[Dict[str, object]] = []

    for profile_id in selected_profiles:
        spec = mod.get_profile(profile_id)
        storage_paths = mod.ensure_profile_storage_paths(app_dir, profile_id)
        bundle_paths = mod._bundle_paths_for_profile(profile_id)

        settings_payload = mod.normalize_settings(mod.load_settings(storage_paths.settings_path))
        replacements_payload = mod.normalize_replacements_payload(
            mod.load_replacements_payload(storage_paths.replacements_path)
        )
        files[bundle_paths["settings"]] = mod._json_bytes(settings_payload)
        files[bundle_paths["replacements"]] = mod._json_bytes(replacements_payload)

        source_texts_dir = os.path.join(app_dir, spec.texts_dir_name)
        if os.path.isdir(source_texts_dir):
            for full_path, rel_path in mod._iter_files_recursive(source_texts_dir):
                archive_path = mod._to_archive_path(os.path.join(bundle_paths["texts_dir"], rel_path))
                try:
                    with open(full_path, "rb") as f:
                        files[archive_path] = f.read()
                except Exception:
                    continue

        profile_entries.append(
            {
                "profile_id": profile_id,
                "settings_path": bundle_paths["settings"],
                "replacements_path": bundle_paths["replacements"],
                "protocol_texts_dir": bundle_paths["texts_dir"],
                "source_texts_dir_name": spec.texts_dir_name,
            }
        )

    if include_doc_templates:
        source_doc_dir = os.path.join(app_dir, "doc")
        if os.path.isdir(source_doc_dir):
            for full_path, rel_path in mod._iter_files_recursive(source_doc_dir):
                archive_path = mod._to_archive_path(os.path.join("assets", "doc", rel_path))
                try:
                    with open(full_path, "rb") as f:
                        files[archive_path] = f.read()
                except Exception:
                    continue

    manifest = {
        "schema_version": mod.BUNDLE_SCHEMA_VERSION,
        "bundle_type": "single_profile" if len(selected_profiles) == 1 else "all_profiles",
        "created_at_utc": mod._now_utc_iso(),
        "profiles": profile_entries,
        "files": mod._build_manifest_files(files),
    }

    target = os.path.abspath(destination_path)
    os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(files.keys()):
            zf.writestr(path, files[path])
        zf.writestr(mod.BUNDLE_MANIFEST_PATH, mod._json_bytes(manifest))

    return mod.BundleExportResult(
        bundle_path=target,
        profile_ids=selected_profiles,
        files_count=len(files),
    )


def export_profile_bundle(
    app_dir: str,
    profile_id: str,
    destination_path: str,
    include_doc_templates: bool = False,
):
    return export_profiles_bundle(
        app_dir=app_dir,
        destination_path=destination_path,
        profile_ids=(profile_id,),
        include_doc_templates=include_doc_templates,
    )


def export_all_profiles_bundle(
    app_dir: str,
    destination_path: str,
    include_doc_templates: bool = False,
):
    mod = _bundle_module()
    profile_ids = tuple(spec.profile_id for spec in mod.iter_profiles())
    return export_profiles_bundle(
        app_dir=app_dir,
        destination_path=destination_path,
        profile_ids=profile_ids,
        include_doc_templates=include_doc_templates,
    )

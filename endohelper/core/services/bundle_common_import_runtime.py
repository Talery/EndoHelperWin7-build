from __future__ import annotations

import importlib
import os
import sys
import zipfile
from typing import Optional, Sequence


def _bundle_module():
    module_name = "endohelper.core.services.bundle_common"
    module = sys.modules.get(module_name)
    if module is None:
        module = importlib.import_module(module_name)
    return module


def import_profiles_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = "merge",
    include_scopes: Optional[Sequence[str]] = None,
):
    mod = _bundle_module()
    import_mode = mod._normalize_import_mode(mode)
    selected_scopes = set(mod._normalize_import_scopes(include_scopes))
    source = os.path.abspath(bundle_path)
    if not os.path.exists(source):
        raise FileNotFoundError(source)

    imported_profiles = []
    files_written = 0
    transaction = mod._ImportTransaction()
    try:
        with zipfile.ZipFile(source, "r") as zf:
            profile_rows = mod._load_bundle_profile_rows(zf)

            for profile_row in profile_rows:
                profile_id = str(profile_row.get("profile_id", "")).strip().lower()
                if not profile_id:
                    continue

                storage_paths = mod.ensure_profile_storage_paths(app_dir, profile_id)
                spec = mod.get_profile(profile_id)
                defaults = mod._bundle_paths_for_profile(profile_id)

                settings_arc = str(profile_row.get("settings_path", defaults["settings"])).strip() or defaults["settings"]
                replacements_arc = str(profile_row.get("replacements_path", defaults["replacements"])).strip() or defaults[
                    "replacements"
                ]
                texts_arc_dir = str(profile_row.get("protocol_texts_dir", defaults["texts_dir"])).strip() or defaults[
                    "texts_dir"
                ]

                profile_changed = False

                if mod.IMPORT_SCOPE_SETTINGS in selected_scopes:
                    transaction.backup_file(storage_paths.settings_path)
                    incoming_settings = mod.normalize_settings(
                        mod._load_json_from_bundle(
                            zf,
                            settings_arc,
                            {},
                            required=True,
                            kind=f"{profile_id} settings",
                        )
                    )
                    if import_mode == mod.IMPORT_MODE_REPLACE:
                        mod._save_settings_payload(storage_paths.settings_path, incoming_settings)
                    else:
                        current_settings = mod.normalize_settings(mod.load_settings(storage_paths.settings_path))
                        merged_settings = dict(current_settings)
                        merged_settings.update(incoming_settings)
                        mod._save_settings_payload(storage_paths.settings_path, merged_settings)
                    files_written += 1
                    profile_changed = True

                if mod.IMPORT_SCOPE_REPLACEMENTS in selected_scopes:
                    transaction.backup_file(storage_paths.replacements_path)
                    incoming_replacements = mod.normalize_replacements_payload(
                        mod._load_json_from_bundle(
                            zf,
                            replacements_arc,
                            {},
                            required=True,
                            kind=f"{profile_id} replacements",
                        )
                    )
                    if import_mode == mod.IMPORT_MODE_REPLACE:
                        mod._save_replacements_payload(storage_paths.replacements_path, incoming_replacements)
                    else:
                        current_replacements = mod.load_replacements_payload(storage_paths.replacements_path)
                        merged_replacements = mod._merge_replacements(current_replacements, incoming_replacements)
                        mod._save_replacements_payload(storage_paths.replacements_path, merged_replacements)
                    files_written += 1
                    profile_changed = True

                if mod.IMPORT_SCOPE_TEXTS in selected_scopes:
                    text_members = mod._iter_bundle_members(zf, texts_arc_dir)
                    target_texts_dir = os.path.join(app_dir, spec.texts_dir_name)
                    if import_mode == mod.IMPORT_MODE_REPLACE:
                        transaction.backup_dir(target_texts_dir)
                    else:
                        for member in text_members:
                            rel = mod._extract_member_rel_path(member, texts_arc_dir)
                            target_path = mod._resolve_safe_target_path(target_texts_dir, rel)
                            transaction.backup_file(target_path)

                    files_written += mod._import_texts_from_bundle(
                        zf=zf,
                        members=text_members,
                        base_prefix=texts_arc_dir,
                        target_dir=target_texts_dir,
                        mode=import_mode,
                    )
                    profile_changed = True

                if profile_changed and profile_id not in imported_profiles:
                    imported_profiles.append(profile_id)

            if mod.IMPORT_SCOPE_DOC_ASSETS in selected_scopes:
                doc_members = mod._iter_bundle_members(zf, mod._to_archive_path(os.path.join("assets", "doc")))
                if doc_members:
                    doc_target_dir = os.path.join(app_dir, "doc")
                    os.makedirs(doc_target_dir, exist_ok=True)
                    for member in doc_members:
                        rel = mod._extract_member_rel_path(member, os.path.join("assets", "doc"))
                        transaction.backup_file(mod._resolve_safe_target_path(doc_target_dir, rel))
                    files_written += mod._import_texts_from_bundle(
                        zf=zf,
                        members=doc_members,
                        base_prefix=mod._to_archive_path(os.path.join("assets", "doc")),
                        target_dir=doc_target_dir,
                        mode=mod.IMPORT_MODE_MERGE,
                    )
    except Exception:
        transaction.rollback()
        raise
    finally:
        transaction.close()

    return mod.BundleImportResult(
        bundle_path=source,
        profile_ids=tuple(imported_profiles),
        files_count=files_written,
        mode=import_mode,
    )


def import_profile_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = "merge",
    include_scopes: Optional[Sequence[str]] = None,
):
    return import_profiles_bundle(
        app_dir=app_dir,
        bundle_path=bundle_path,
        mode=mode,
        include_scopes=include_scopes,
    )

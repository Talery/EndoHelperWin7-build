from __future__ import annotations

import importlib
import os
import sys
import zipfile
from typing import Dict, List, Mapping, Tuple


def _bundle_module():
    module_name = "endohelper.core.services.bundle_common"
    module = sys.modules.get(module_name)
    if module is None:
        module = importlib.import_module(module_name)
    return module


def _build_diff_rows_from_flat_maps(
    profile_id: str,
    scope: str,
    existing: Mapping[str, str],
    incoming: Mapping[str, str],
    mode: str,
):
    mod = _bundle_module()
    rows = []
    existing_map = dict(existing or {})
    incoming_map = dict(incoming or {})
    all_keys = sorted(set(existing_map.keys()) | set(incoming_map.keys()))
    for key in all_keys:
        has_old = key in existing_map
        has_new = key in incoming_map
        old_val = existing_map.get(key, "")
        new_val = incoming_map.get(key, "")
        action = ""
        if has_new and not has_old:
            action = "add"
        elif has_new and has_old and old_val != new_val:
            action = "update"
        elif has_old and not has_new and mode == mod.IMPORT_MODE_REPLACE:
            action = "remove"
        if not action:
            continue
        rows.append(
            mod.ImportDiffRow(
                profile_id=profile_id,
                scope=scope,
                key=str(key),
                action=action,
                current_value=str(old_val if has_old else ""),
                incoming_value=str(new_val if has_new else ""),
            )
        )
    return rows


def _build_profile_import_preview(
    zf: zipfile.ZipFile,
    app_dir: str,
    profile_row: Mapping[str, object],
    mode: str,
) -> Tuple[object, List[object]]:
    mod = _bundle_module()
    profile_id = str(profile_row.get("profile_id", "")).strip().lower()
    storage_paths = mod.ensure_profile_storage_paths(app_dir, profile_id)
    spec = mod.get_profile(profile_id)
    defaults = mod._bundle_paths_for_profile(profile_id)

    settings_arc = str(profile_row.get("settings_path", defaults["settings"])).strip() or defaults["settings"]
    replacements_arc = str(profile_row.get("replacements_path", defaults["replacements"])).strip() or defaults[
        "replacements"
    ]
    texts_arc_dir = str(profile_row.get("protocol_texts_dir", defaults["texts_dir"])).strip() or defaults["texts_dir"]

    existing_settings = mod._flatten_mapping_for_diff(mod.normalize_settings(mod.load_settings(storage_paths.settings_path)))
    incoming_settings = mod._flatten_mapping_for_diff(
        mod.normalize_settings(
            mod._load_json_from_bundle(
                zf,
                settings_arc,
                {},
                required=True,
                kind=f"{profile_id} settings",
            )
        )
    )
    settings_rows = _build_diff_rows_from_flat_maps(
        profile_id=profile_id,
        scope="settings",
        existing=existing_settings,
        incoming=incoming_settings,
        mode=mode,
    )

    existing_replacements = mod._flatten_replacements_for_diff(mod.load_replacements_payload(storage_paths.replacements_path))
    incoming_replacements = mod._flatten_replacements_for_diff(
        mod._load_json_from_bundle(
            zf,
            replacements_arc,
            {},
            required=True,
            kind=f"{profile_id} replacements",
        )
    )
    replacements_rows = _build_diff_rows_from_flat_maps(
        profile_id=profile_id,
        scope="replacements",
        existing=existing_replacements,
        incoming=incoming_replacements,
        mode=mode,
    )

    text_members = mod._iter_bundle_members(zf, texts_arc_dir)
    incoming_text_signatures: Dict[str, str] = {}
    for member in text_members:
        rel = mod._extract_member_rel_path(member, texts_arc_dir)
        try:
            incoming_text_signatures[rel] = mod._blob_signature(zf.read(member))
        except Exception:
            continue

    target_texts_dir = os.path.join(app_dir, spec.texts_dir_name)
    existing_text_signatures = mod._collect_existing_text_signatures(target_texts_dir)
    texts_rows = _build_diff_rows_from_flat_maps(
        profile_id=profile_id,
        scope="texts",
        existing=existing_text_signatures,
        incoming=incoming_text_signatures,
        mode=mode,
    )

    all_rows = [*settings_rows, *replacements_rows, *texts_rows]

    def _count(scope: str, action: str) -> int:
        return sum(1 for row in all_rows if row.scope == scope and row.action == action)

    preview = mod.ProfileImportPreview(
        profile_id=profile_id,
        settings_added=_count("settings", "add"),
        settings_updated=_count("settings", "update"),
        settings_removed=_count("settings", "remove"),
        replacements_added=_count("replacements", "add"),
        replacements_updated=_count("replacements", "update"),
        replacements_removed=_count("replacements", "remove"),
        texts_added=_count("texts", "add"),
        texts_updated=_count("texts", "update"),
        texts_removed=_count("texts", "remove"),
    )
    return preview, all_rows


def preview_profiles_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = "merge",
):
    mod = _bundle_module()
    import_mode = mod._normalize_import_mode(mode)
    source = os.path.abspath(bundle_path)
    if not os.path.exists(source):
        raise FileNotFoundError(source)

    previews = []
    diff_rows = []
    with zipfile.ZipFile(source, "r") as zf:
        profile_rows = mod._load_bundle_profile_rows(zf)
        for profile_row in profile_rows:
            preview_row, rows = _build_profile_import_preview(zf, app_dir, profile_row, import_mode)
            previews.append(preview_row)
            diff_rows.extend(rows)
        doc_files_count = len(mod._iter_bundle_members(zf, mod._to_archive_path(os.path.join("assets", "doc"))))

    return mod.BundleImportPreview(
        bundle_path=source,
        profile_ids=tuple(preview.profile_id for preview in previews),
        mode=import_mode,
        profile_previews=tuple(previews),
        diff_rows=tuple(diff_rows),
        doc_files_count=doc_files_count,
    )


def preview_profile_bundle(
    app_dir: str,
    bundle_path: str,
    mode: str = "merge",
):
    return preview_profiles_bundle(app_dir=app_dir, bundle_path=bundle_path, mode=mode)


def build_import_preview_lines(preview) -> List[str]:
    rows = list(preview.profile_previews or ())
    lines = [
        f"Режим: {preview.mode}",
        f"Профилей в пакете: {len(rows)}",
    ]
    for row in rows:
        lines.append(f"- {row.profile_id}:")
        lines.append(
            f"  settings +{row.settings_added} ~{row.settings_updated} -{row.settings_removed}; "
            f"replacements +{row.replacements_added} ~{row.replacements_updated} -{row.replacements_removed}; "
            f"texts +{row.texts_added} ~{row.texts_updated} -{row.texts_removed}"
        )
    if preview.doc_files_count:
        lines.append(f"doc шаблонов в пакете: {preview.doc_files_count}")
    return lines

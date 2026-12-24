from __future__ import annotations

from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import endohelper.core.services.bundle_common_support_core as _core
import endohelper.core.services.bundle_common_support_diff as _diff
import endohelper.core.services.bundle_common_support_import as _import_helpers

_RollbackEntry = _core._RollbackEntry
_ImportTransaction = _core._ImportTransaction


def _known_profile_ids() -> Tuple[str, ...]:
    return _core._known_profile_ids()


def _to_archive_path(path: str) -> str:
    return _core._to_archive_path(path)


def _sanitize_relative_archive_path(path: str) -> str:
    return _core._sanitize_relative_archive_path(path)


def _resolve_safe_target_path(target_dir: str, rel_path: str) -> str:
    return _core._resolve_safe_target_path(target_dir, rel_path)


def _extract_member_rel_path(member: str, base_prefix: str) -> str:
    return _core._extract_member_rel_path(member, base_prefix)


def _now_utc_iso() -> str:
    return _core._now_utc_iso()


def _sha256_bytes(data: bytes) -> str:
    return _core._sha256_bytes(data)


def _json_bytes(payload: Mapping) -> bytes:
    return _core._json_bytes(payload)


def _iter_files_recursive(base_dir: str) -> Iterable[Tuple[str, str]]:
    return _core._iter_files_recursive(base_dir)


def _dedupe_profile_ids(profile_ids: Sequence[str]) -> Tuple[str, ...]:
    return _core._dedupe_profile_ids(profile_ids)


def _normalize_import_mode(mode: str) -> str:
    return _core._normalize_import_mode(mode)


def _normalize_import_scopes(
    include_scopes: Optional[Sequence[str]],
    *,
    default_scopes: Tuple[str, ...],
) -> Tuple[str, ...]:
    return _core._normalize_import_scopes(include_scopes, default_scopes=default_scopes)


def _shorten_text(value: str, max_len: int = 180) -> str:
    return _diff._shorten_text(value, max_len=max_len)


def _display_value(value: object) -> str:
    return _diff._display_value(value)


def _diff_flat_maps(existing: Mapping, incoming: Mapping) -> Tuple[int, int, int]:
    return _diff._diff_flat_maps(existing, incoming)


def _flatten_mapping_for_diff(value: object, prefix: str = "") -> Dict[str, str]:
    return _diff._flatten_mapping_for_diff(value, prefix=prefix)


def _flatten_replacements_for_diff(payload: Mapping) -> Dict[str, str]:
    return _diff._flatten_replacements_for_diff(payload)


def _blob_signature(data: bytes) -> str:
    return _diff._blob_signature(data)


def _collect_existing_text_files(base_dir: str) -> Dict[str, str]:
    return _diff._collect_existing_text_files(base_dir)


def _collect_existing_text_signatures(base_dir: str) -> Dict[str, str]:
    return _diff._collect_existing_text_signatures(base_dir)


def _read_manifest(zf, *, manifest_path: str, schema_version: int) -> Dict[str, object]:
    return _core._read_manifest(zf, manifest_path=manifest_path, schema_version=schema_version)


def _validate_manifest(manifest: Mapping[str, object]) -> List[Dict[str, object]]:
    return _core._validate_manifest(manifest)


def _load_bundle_profile_rows(
    zf,
    *,
    manifest_path: str,
    schema_version: int,
) -> List[Dict[str, object]]:
    return _core._load_bundle_profile_rows(zf, manifest_path=manifest_path, schema_version=schema_version)


def _build_manifest_files(files: Mapping[str, bytes]) -> List[Dict[str, object]]:
    return _core._build_manifest_files(files)


def _bundle_paths_for_profile(profile_id: str) -> Dict[str, str]:
    return _core._bundle_paths_for_profile(profile_id)


def _save_settings_payload(path: str, payload: Mapping) -> None:
    _import_helpers._save_settings_payload(path, payload)


def _save_replacements_payload(path: str, payload: Mapping) -> None:
    _import_helpers._save_replacements_payload(path, payload)


def _load_json_from_bundle(
    zf,
    path: str,
    default: Mapping,
    *,
    required: bool = False,
    kind: str = "JSON payload",
) -> Dict:
    return _import_helpers._load_json_from_bundle(
        zf,
        path,
        default,
        required=required,
        kind=kind,
    )


def _merge_replacements(existing_payload: Mapping, incoming_payload: Mapping) -> Dict[str, Dict[str, str]]:
    return _import_helpers._merge_replacements(existing_payload, incoming_payload)


def _iter_bundle_members(zf, prefix: str) -> List[str]:
    return _import_helpers._iter_bundle_members(zf, prefix)


def _import_texts_from_bundle(
    zf,
    members: Sequence[str],
    base_prefix: str,
    target_dir: str,
    mode: str,
) -> int:
    return _import_helpers._import_texts_from_bundle(
        zf,
        members,
        base_prefix,
        target_dir,
        mode,
    )

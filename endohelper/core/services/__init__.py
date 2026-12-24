"""Compatibility facade for service-layer imports.

Direct imports from concrete submodules are preferred. This package-level
facade is kept for backwards compatibility and resolves exports lazily.
"""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Dict, Tuple

_MODULE_EXPORTS: Dict[str, Tuple[str, ...]] = {
    "generation_service": (
        "GenerationRequest",
        "GenerationResult",
        "build_generation_request",
        "build_prepare_generation_log_lines",
        "build_replacements_applied_log_lines",
        "resolve_generation_output_dir",
        "resolve_save_dialog_initial_dir",
        "prepare_generation",
        "validate_generation_inputs",
    ),
    "document_service": (
        "fill_template_document",
        "preview_template_document",
        "print_document_with_dialog",
    ),
    "protocol_service": (
        "BASE_DEFAULTS_KEY",
        "ModuleRowState",
        "ProtocolAssets",
        "SectionModules",
        "build_module_rows",
        "build_section_cache_key",
        "build_auto_conclusion",
        "build_protocol_conclusion_text",
        "extract_selected_module_names",
        "extract_base_defaults",
        "resolve_section_text",
        "build_section_text",
        "ensure_protocol_assets",
        "has_cm_placeholder",
        "load_protocol_assets",
        "load_template_variants",
        "module_label",
        "module_param_keys",
        "module_needs_cm",
        "module_params_cache_key",
        "pick_default_choice",
        "pick_default_choice_for_section",
        "pick_default_choices",
        "update_module_params",
    ),
    "sheet_service": (
        "SheetSelectorUiState",
        "SheetSelectionResult",
        "SheetSelectorData",
        "build_sheet_selector_ui_state",
        "load_sheet_selector_data",
        "pick_initial_sheet_name",
        "pick_sheet_engine",
        "resolve_sheet_selection_save",
    ),
    "profile_bundle_service": (
        "BundleExportResult",
        "BundleImportResult",
        "BundleImportPreview",
        "ImportDiffRow",
        "ProfileImportPreview",
        "IMPORT_MODE_MERGE",
        "IMPORT_MODE_REPLACE",
        "IMPORT_SCOPE_SETTINGS",
        "IMPORT_SCOPE_REPLACEMENTS",
        "IMPORT_SCOPE_TEXTS",
        "IMPORT_SCOPE_DOC_ASSETS",
        "IMPORT_SCOPES_DEFAULT",
        "PROFILE_BUNDLE_EXT",
        "ALL_PROFILES_BUNDLE_EXT",
        "build_bundle_default_filename",
        "build_import_preview_lines",
        "export_profile_bundle",
        "export_all_profiles_bundle",
        "export_profiles_bundle",
        "preview_profile_bundle",
        "preview_profiles_bundle",
        "import_profile_bundle",
        "import_profiles_bundle",
    ),
    "menu_service": (
        "ColumnMappingDialogData",
        "build_column_mapping_dialog_data",
        "build_current_paths_log_lines",
        "build_settings_payload",
        "ensure_existing_dir",
        "format_base_section_state_message",
        "format_shorten_logs_state_message",
        "normalize_picked_path",
        "resolve_dialog_initial_dir",
        "resolve_column_mapping_save",
    ),
    "hotkeys_service": (
        "HOTKEY_ACTIONS",
        "HOTKEY_ACTION_LABELS",
        "DEFAULT_HOTKEYS_MAP",
        "format_hotkey_for_ui",
        "normalize_hotkeys_map",
        "parse_hotkey_sequence",
    ),
    "profile_service": (
        "ProfileSpec",
        "ProfilePaths",
        "DEFAULT_PROFILE_ID",
        "PROFILE_GASTROSCOPY",
        "PROFILE_COLONOSCOPY",
        "PROFILE_BRONCHOSCOPY",
        "PROFILE_OPERATION",
        "available_profile_ids",
        "get_profile",
        "iter_profiles",
        "normalize_profile_id",
        "ensure_profile_storage_paths",
        "resolve_section_template_files",
        "resolve_section_module_files",
        "resolve_legacy_profile_paths",
        "resolve_profile_paths",
    ),
    "operation_table_sources_service": (
        "OperationTableSource",
        "normalize_operation_table_sources",
        "operation_table_sources_to_payload",
        "resolve_operation_table_source",
    ),
}

_SUBMODULE_EXPORTS = (
    "bundle_common",
    "bundle_diff",
    "bundle_export",
    "bundle_import",
    "conclusion_order_service",
    "document_service",
    "generation_service",
    "hotkeys_service",
    "menu_service",
    "operation_service",
    "operation_table_sources_service",
    "profile_bundle_service",
    "profile_service",
    "protocol_service",
    "sheet_service",
    "update_service",
)

_EXPORT_TO_MODULE = {
    export_name: module_name
    for module_name, export_names in _MODULE_EXPORTS.items()
    for export_name in export_names
}

__all__ = tuple(_EXPORT_TO_MODULE) + _SUBMODULE_EXPORTS


def __getattr__(name: str):
    module_name = _EXPORT_TO_MODULE.get(name)
    if module_name is not None:
        module = import_module(f"{__name__}.{module_name}")
        value = getattr(module, name)
        globals()[name] = value
        return value

    if name in _SUBMODULE_EXPORTS:
        module = import_module(f"{__name__}.{name}")
        globals()[name] = module
        return module

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return sorted(set(globals()) | set(__all__))


if TYPE_CHECKING:
    from endohelper.core.services.document_service import (
        fill_template_document,
        preview_template_document,
        print_document_with_dialog,
    )
    from endohelper.core.services.generation_service import (
        GenerationRequest,
        GenerationResult,
        build_generation_request,
        build_prepare_generation_log_lines,
        build_replacements_applied_log_lines,
        prepare_generation,
        resolve_generation_output_dir,
        resolve_save_dialog_initial_dir,
        validate_generation_inputs,
    )
    from endohelper.core.services.hotkeys_service import (
        DEFAULT_HOTKEYS_MAP,
        HOTKEY_ACTION_LABELS,
        HOTKEY_ACTIONS,
        format_hotkey_for_ui,
        normalize_hotkeys_map,
        parse_hotkey_sequence,
    )
    from endohelper.core.services.menu_service import (
        ColumnMappingDialogData,
        build_column_mapping_dialog_data,
        build_current_paths_log_lines,
        build_settings_payload,
        ensure_existing_dir,
        format_base_section_state_message,
        format_shorten_logs_state_message,
        normalize_picked_path,
        resolve_column_mapping_save,
        resolve_dialog_initial_dir,
    )
    from endohelper.core.services.operation_table_sources_service import (
        OperationTableSource,
        normalize_operation_table_sources,
        operation_table_sources_to_payload,
        resolve_operation_table_source,
    )
    from endohelper.core.services.profile_bundle_service import (
        ALL_PROFILES_BUNDLE_EXT,
        IMPORT_MODE_MERGE,
        IMPORT_MODE_REPLACE,
        IMPORT_SCOPES_DEFAULT,
        IMPORT_SCOPE_DOC_ASSETS,
        IMPORT_SCOPE_REPLACEMENTS,
        IMPORT_SCOPE_SETTINGS,
        IMPORT_SCOPE_TEXTS,
        PROFILE_BUNDLE_EXT,
        BundleExportResult,
        BundleImportPreview,
        BundleImportResult,
        ImportDiffRow,
        ProfileImportPreview,
        build_bundle_default_filename,
        build_import_preview_lines,
        export_all_profiles_bundle,
        export_profile_bundle,
        export_profiles_bundle,
        import_profile_bundle,
        import_profiles_bundle,
        preview_profile_bundle,
        preview_profiles_bundle,
    )
    from endohelper.core.services.profile_service import (
        DEFAULT_PROFILE_ID,
        PROFILE_BRONCHOSCOPY,
        PROFILE_COLONOSCOPY,
        PROFILE_GASTROSCOPY,
        PROFILE_OPERATION,
        ProfilePaths,
        ProfileSpec,
        available_profile_ids,
        ensure_profile_storage_paths,
        get_profile,
        iter_profiles,
        normalize_profile_id,
        resolve_legacy_profile_paths,
        resolve_profile_paths,
        resolve_section_module_files,
        resolve_section_template_files,
    )
    from endohelper.core.services.protocol_service import (
        BASE_DEFAULTS_KEY,
        ModuleRowState,
        ProtocolAssets,
        SectionModules,
        build_auto_conclusion,
        build_module_rows,
        build_protocol_conclusion_text,
        build_section_cache_key,
        build_section_text,
        ensure_protocol_assets,
        extract_base_defaults,
        extract_selected_module_names,
        has_cm_placeholder,
        load_protocol_assets,
        load_template_variants,
        module_label,
        module_param_keys,
        module_needs_cm,
        module_params_cache_key,
        pick_default_choice,
        pick_default_choice_for_section,
        pick_default_choices,
        resolve_section_text,
        update_module_params,
    )
    from endohelper.core.services.sheet_service import (
        SheetSelectionResult,
        SheetSelectorData,
        SheetSelectorUiState,
        build_sheet_selector_ui_state,
        load_sheet_selector_data,
        pick_initial_sheet_name,
        pick_sheet_engine,
        resolve_sheet_selection_save,
    )

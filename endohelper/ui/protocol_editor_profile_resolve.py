from typing import Dict


class ProtocolEditorProfileResolveMixin:
    @staticmethod
    def _protocol_editor_module():
        from endohelper.ui import protocol_editor as protocol_editor_module

        return protocol_editor_module

    @staticmethod
    def _module_for(instance):
        getter = getattr(instance, "_protocol_editor_module", None)
        if callable(getter):
            try:
                return getter()
            except Exception:
                pass
        return ProtocolEditorProfileResolveMixin._protocol_editor_module()

    def _resolve_profile_items(self, master):
        module = ProtocolEditorProfileResolveMixin._module_for(self)
        getter = getattr(master, "_iter_profiles", None)
        raw_items = ()
        if callable(getter):
            try:
                raw_items = getter() or ()
            except Exception:
                raw_items = ()
        if not raw_items:
            try:
                raw_items = module.iter_profiles()
            except Exception:
                raw_items = ()

        out = []
        for spec in raw_items:
            profile_id = str(getattr(spec, "profile_id", "") or "").strip()
            label = str(getattr(spec, "button_label", "") or "").strip()
            if profile_id and label:
                out.append((label, profile_id))
        return out

    def _sync_profile_selector_from_master(self, master):
        module = ProtocolEditorProfileResolveMixin._module_for(self)
        items = getattr(self, "profile_items", []) or []
        if not items:
            return
        current_id = module.normalize_profile_id(str(getattr(master, "active_profile_id", "") or "").strip())
        label = self.profile_id_to_label.get(current_id)
        if not label:
            label = items[0][0]
        try:
            self.profile_var.set(label)
        except Exception:
            pass

    def _resolve_editor_texts_dir(self, master) -> str:
        var = getattr(master, "texts_dir_var", None)
        if var is not None and hasattr(var, "get"):
            try:
                value = str(var.get() or "").strip()
                if value:
                    return value
            except Exception:
                pass
        return str(getattr(self, "texts_dir", "") or "").strip()

    def _resolve_section_titles(self, master):
        getter = getattr(master, "_get_section_titles", None)
        if callable(getter):
            try:
                data = getter() or {}
                if isinstance(data, dict):
                    return dict(data)
            except Exception:
                pass
        return {}

    def _resolve_visible_sections(self, master):
        getter = getattr(master, "_get_visible_sections", None)
        if callable(getter):
            try:
                data = getter() or ()
                if isinstance(data, (list, tuple, set)):
                    return tuple(str(section or "").strip() for section in data)
            except Exception:
                pass
        return ()

    def _resolve_section_template_files(self, master):
        getter = getattr(master, "_get_section_template_files", None)
        if callable(getter):
            try:
                data = getter() or {}
                if isinstance(data, dict):
                    return dict(data)
            except Exception:
                pass
        return {}

    def _resolve_section_module_files(self, master):
        getter = getattr(master, "_get_section_module_files", None)
        if callable(getter):
            try:
                data = getter() or {}
                if isinstance(data, dict):
                    return dict(data)
            except Exception:
                pass
        return {}

    def _resolve_replacements_path(self, master):
        getter = getattr(master, "_get_replacements_path", None)
        if callable(getter):
            try:
                path = str(getter() or "").strip()
                if path:
                    return path
            except Exception:
                pass
        return ""

    def _resolve_hotkeys_map(self, master, external_map) -> Dict[str, str]:
        module = ProtocolEditorProfileResolveMixin._module_for(self)
        if isinstance(external_map, dict):
            return module.normalize_hotkeys_map(external_map)
        if hasattr(master, "hotkeys_map"):
            try:
                return module.normalize_hotkeys_map(getattr(master, "hotkeys_map", {}))
            except Exception:
                pass
        return module.normalize_hotkeys_map({})

    def _resolve_mode_kind(self, master) -> str:
        getter = getattr(master, "_get_mode_kind", None)
        if callable(getter):
            try:
                mode = str(getter() or "").strip().lower()
                if mode in {"operation", "endoscopy"}:
                    return mode
            except Exception:
                pass
        getter = getattr(master, "_get_active_profile_spec", None)
        if callable(getter):
            try:
                spec = getter()
                mode = str(getattr(spec, "mode_kind", "endoscopy") or "").strip().lower()
                if mode in {"operation", "endoscopy"}:
                    return mode
            except Exception:
                pass
        return "endoscopy"

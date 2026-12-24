class AppStateStorageMigrateMixin:
    @staticmethod
    def _app_state_module():
        from endohelper.ui import app_state as app_state_module

        return app_state_module

    def _migrate_profile_template_files(self, profile_id: str, texts_dir: str) -> None:
        module = self._app_state_module()
        target_names = module.resolve_section_template_files(profile_id)
        for section in module._ALL_SECTIONS:
            legacy_name = module.DEFAULT_SECTION_TEMPLATE_FILES.get(section, "")
            target_name = str(target_names.get(section, "")).strip()
            if not legacy_name or not target_name or legacy_name == target_name:
                continue

            legacy_path = module.os.path.join(texts_dir, legacy_name)
            target_path = module.os.path.join(texts_dir, target_name)
            if module.os.path.exists(target_path) or not module.os.path.exists(legacy_path):
                continue
            try:
                module.shutil.copy2(legacy_path, target_path)
            except Exception:
                pass

    def _migrate_profile_module_files(self, profile_id: str, texts_dir: str) -> None:
        module = self._app_state_module()
        target_names = module.resolve_section_module_files(profile_id)
        for section in module._ALL_SECTIONS:
            legacy_name = module.DEFAULT_SECTION_MODULE_FILES.get(section, "")
            target_name = str(target_names.get(section, "")).strip()
            if not legacy_name or not target_name or legacy_name == target_name:
                continue

            legacy_path = module.os.path.join(texts_dir, legacy_name)
            target_path = module.os.path.join(texts_dir, target_name)
            if module.os.path.exists(target_path) or not module.os.path.exists(legacy_path):
                continue
            try:
                module.shutil.copy2(legacy_path, target_path)
            except Exception:
                pass

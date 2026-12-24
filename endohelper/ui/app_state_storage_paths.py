from endohelper.core.services.doc_templates import resolve_doc_templates
from endohelper.ui.app_state_storage_migrate import AppStateStorageMigrateMixin


class AppStateStoragePathsMixin(AppStateStorageMigrateMixin):
    def _profile_state_path(self) -> str:
        module = self._app_state_module()
        return module.os.path.join(module.get_app_dir(), module.PROFILE_STATE_FILE)

    def _iter_profiles(self):
        module = self._app_state_module()
        return module.iter_profiles()

    def _get_settings_path(self) -> str:
        module = self._app_state_module()
        paths = module.ensure_profile_storage_paths(
            module.get_app_dir(),
            getattr(self, "active_profile_id", module.DEFAULT_PROFILE_ID),
        )
        return paths.settings_path

    def _get_replacements_path(self) -> str:
        module = self._app_state_module()
        paths = module.ensure_profile_storage_paths(
            module.get_app_dir(),
            getattr(self, "active_profile_id", module.DEFAULT_PROFILE_ID),
        )
        return paths.replacements_path

    def _ensure_profile_texts_dir(self, profile_id: str) -> str:
        module = self._app_state_module()
        spec = module.get_profile(profile_id)
        target = module.normalize_path(module.ensure_protocol_texts_near_exe(spec.texts_dir_name))
        target = target or module.os.path.join(module.get_app_dir(), spec.texts_dir_name)

        if module.os.path.isdir(target):
            self._migrate_profile_template_files(profile_id, target)
            self._migrate_profile_module_files(profile_id, target)
            return target

        source = module.normalize_path(module.ensure_protocol_texts_near_exe(module.DEFAULT_TEXTS_DIR))
        try:
            if source and module.os.path.isdir(source) and module.os.path.abspath(source) != module.os.path.abspath(target):
                module.shutil.copytree(source, target)
            else:
                module.os.makedirs(target, exist_ok=True)
        except Exception:
            try:
                module.os.makedirs(target, exist_ok=True)
            except Exception:
                pass
        self._migrate_profile_template_files(profile_id, target)
        self._migrate_profile_module_files(profile_id, target)
        return target

    def _resolve_texts_dir_for_profile(self, settings: dict, profile_id: str) -> str:
        module = self._app_state_module()
        configured = str((settings or {}).get("texts_dir", "")).strip()
        if configured and module.os.path.isdir(configured):
            return configured
        return self._ensure_profile_texts_dir(profile_id)

    def _load_profile_settings(self, profile_id: str) -> dict:
        module = self._app_state_module()
        app_dir = module.get_app_dir()
        paths = module.ensure_profile_storage_paths(app_dir, profile_id)
        return resolve_doc_templates(app_dir, profile_id, module.load_settings(paths.settings_path))

    def _get_default_texts_dir(self) -> str:
        module = self._app_state_module()
        return self._ensure_profile_texts_dir(getattr(self, "active_profile_id", module.DEFAULT_PROFILE_ID))

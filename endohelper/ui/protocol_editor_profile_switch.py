from endohelper.ui.protocol_editor_profile_resolve import ProtocolEditorProfileResolveMixin


class ProtocolEditorProfileSwitchMixin(ProtocolEditorProfileResolveMixin):
    def _on_profile_selected(self):
        label = str(self.profile_var.get() or "").strip()
        target_id = str(self.profile_label_to_id.get(label, "") or "").strip()
        if not target_id:
            return
        self._switch_profile_from_editor(target_id)

    def _switch_profile_from_editor(self, target_id: str) -> bool:
        module = ProtocolEditorProfileResolveMixin._module_for(self)
        master = getattr(self, "master", None)
        switch_profile = getattr(master, "switch_profile", None)
        if not callable(switch_profile):
            self._set_status("\u041f\u0435\u0440\u0435\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u0435 \u043f\u0440\u043e\u0444\u0438\u043b\u044f \u043d\u0435\u0434\u043e\u0441\u0442\u0443\u043f\u043d\u043e.", ok=False)
            return False

        current_id = module.normalize_profile_id(str(getattr(master, "active_profile_id", "") or "").strip())
        target_id = module.normalize_profile_id(str(target_id or "").strip())
        if not target_id or target_id == current_id:
            self._sync_profile_selector_from_master(master)
            return False

        try:
            switch_profile(target_id)
        except Exception as exc:
            self._set_status(f"\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u043f\u0435\u0440\u0435\u043a\u043b\u044e\u0447\u0438\u0442\u044c \u043f\u0440\u043e\u0444\u0438\u043b\u044c: {exc}", ok=False)
            self._sync_profile_selector_from_master(master)
            return False

        texts_dir = self._resolve_editor_texts_dir(master)
        if not texts_dir:
            self._set_status(
                "\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u043e\u043f\u0440\u0435\u0434\u0435\u043b\u0438\u0442\u044c "
                "\u043f\u0430\u043f\u043a\u0443 \u0442\u0435\u043a\u0441\u0442\u043e\u0432 \u043d\u043e\u0432\u043e\u0433\u043e "
                "\u043f\u0440\u043e\u0444\u0438\u043b\u044f.",
                ok=False,
            )
            self._sync_profile_selector_from_master(master)
            return False

        try:
            old_geometry = self.geometry()
        except Exception:
            old_geometry = ""

        try:
            new_window = module.ProtocolEditorWindow(
                master,
                texts_dir=texts_dir,
                on_saved=self.on_saved,
                log=self.log,
                hotkeys_map=getattr(master, "hotkeys_map", {}),
            )
            if old_geometry:
                try:
                    new_window.geometry(old_geometry)
                except Exception:
                    pass
            try:
                if self.log:
                    self.log.log_info(
                        "[FIX] \u041f\u0435\u0440\u0435\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u0435 "
                        f"\u043f\u0440\u043e\u0444\u0438\u043b\u044f \u0438\u0437 "
                        f"\u0440\u0435\u0434\u0430\u043a\u0442\u043e\u0440\u0430: {current_id} -> {target_id}"
                    )
            except Exception:
                pass
            self.destroy()
            return True
        except Exception as exc:
            self._set_status(
                "\u041f\u0440\u043e\u0444\u0438\u043b\u044c \u043f\u0435\u0440\u0435\u043a\u043b\u044e\u0447\u0451\u043d, "
                f"\u043d\u043e \u043e\u043a\u043d\u043e \u0440\u0435\u0434\u0430\u043a\u0442\u043e\u0440\u0430 "
                f"\u043d\u0435 \u043e\u0442\u043a\u0440\u044b\u043b\u043e\u0441\u044c: {exc}",
                ok=False,
            )
            self._sync_profile_selector_from_master(master)
            return False

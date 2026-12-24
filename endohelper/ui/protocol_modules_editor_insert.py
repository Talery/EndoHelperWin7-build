from endohelper.core.protocol_modules import module_insert_text
from endohelper.core.services.protocol_service import module_label


class ProtocolModulesEditorInsertMixin:
    def on_insert_module_clicked(self, section: str, name: str):
        defs = {
            "esophagus": self.esophagus_modules,
            "stomach": self.stomach_modules,
            "duodenum": self.duodenum_modules,
        }.get(section, {}) or {}
        module_def = defs.get(name)
        if not module_def:
            return

        params = (self.module_params.get(section, {}) or {}).get(name, {}) or {}
        text_to_insert = module_insert_text(module_def, params)
        if not text_to_insert:
            try:
                self.log_info(f'Модуль "{module_label(name)}": insert-текст не задан.')
            except Exception:
                pass
            return

        ctx = self._get_section_context(section)
        if not ctx:
            return
        txt = ctx[0]
        if not txt:
            return

        try:
            insert_index = txt.index("insert")
        except Exception:
            insert_index = "end-1c"
        try:
            # Keep insert action as a standalone undo step.
            txt.edit_separator()
        except Exception:
            pass
        try:
            txt.insert(insert_index, text_to_insert)
            try:
                txt.edit_separator()
            except Exception:
                pass
            txt.focus_set()
        except Exception:
            return

        applied = getattr(self, "insert_modules_applied", {}) or {}
        section_items = list(applied.get(section, []) or [])
        if name not in section_items:
            section_items.append(name)
        applied[section] = section_items
        self.insert_modules_applied = applied
        self._save_settings_prefer_debounced()
        controller_getter = getattr(self, "_get_protocol_controller", None)
        if callable(controller_getter):
            try:
                controller_getter().on_conclusion_inputs_changed()
            except Exception:
                self.rebuild_conclusion()
        else:
            self.rebuild_conclusion()

        try:
            self.log_info(f'Вставка модуля: {module_label(name)}')
        except Exception:
            pass

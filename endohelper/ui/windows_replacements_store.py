import os
from tkinter import ttk

from endohelper.config.replacements_store import save_replacements


class ReplacementsWindowStoreMixin:
    def _load_map_to_tree(self, tree: ttk.Treeview, mapping: dict):
        # Загрузить словарь замен в таблицу.
        tree.delete(*tree.get_children())
        for k in sorted(mapping.keys(), key=lambda x: x.lower()):
            tree.insert("", "end", values=(k, mapping[k]))

    def _load_all_to_tables(self):
        # Заполнить все таблицы данными.
        self._load_map_to_tree(self.tab_device["tree"], self.device_map)
        self._load_map_to_tree(self.tab_doctor["tree"], self.doctor_map)
        self._load_map_to_tree(self.tab_nurse["tree"], self.nurse_map)

    def _tree_to_map(self, tree: ttk.Treeview) -> dict:
        # Прочитать значения из таблицы в словарь.
        result = {}
        for iid in tree.get_children():
            k, v = tree.item(iid, "values")
            ks = str(k).strip()
            vs = str(v).strip()
            if ks:
                result[ks] = vs
        return result

    def save(self):
        # Сохранить изменения в replacements.json.
        self.device_map = self._tree_to_map(self.tab_device["tree"])
        self.doctor_map = self._tree_to_map(self.tab_doctor["tree"])
        self.nurse_map = self._tree_to_map(self.tab_nurse["tree"])
        saved = save_replacements(
            self.device_map,
            self.doctor_map,
            self.nurse_map,
            self.replacements_path or None,
        )
        if not saved:
            self.log_err("Не удалось сохранить replacements.json (ошибка записи).")
            return
        file_name = "replacements.json"
        if self.replacements_path:
            file_name = os.path.basename(self.replacements_path) or file_name
        if self.profile_label:
            self.log_ok(f"Замены сохранены в {file_name} ({self.profile_label})")
        else:
            self.log_ok(f"Замены сохранены в {file_name}")

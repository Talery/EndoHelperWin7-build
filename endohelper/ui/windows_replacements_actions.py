from tkinter import ttk


class ReplacementsWindowActionsMixin:
    def _add_or_update(self, tree: ttk.Treeview, ent_from: ttk.Entry, ent_to: ttk.Entry):
        # Добавить или обновить запись замены.
        k = ent_from.get().strip()
        v = ent_to.get().strip()
        if not k:
            self.log_err("Замены: пустое значение 'Excel' — не добавлено")
            return

        for iid in tree.get_children():
            kk, _vv = tree.item(iid, "values")
            if str(kk).strip() == k:
                tree.item(iid, values=(k, v))
                self.log_ok(f"Замены: обновлено '{k}' → '{v}'")
                return

        tree.insert("", "end", values=(k, v))
        self.log_ok(f"Замены: добавлено '{k}' → '{v}'")

    def _delete_selected(self, tree: ttk.Treeview):
        # Удалить выделенные записи замен.
        sel = tree.selection()
        if not sel:
            self.log_info("Замены: ничего не выбрано для удаления")
            return
        for iid in sel:
            vals = tree.item(iid, "values")
            tree.delete(iid)
            if vals:
                self.log_info(f"Замены: удалено '{vals[0]}'")

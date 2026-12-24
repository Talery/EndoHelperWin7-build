from endohelper.ui.editors.text_guard import safe_ui_text


def add_or_update_replacement(tab, label: str, tree, ent_from, ent_to, *, ui) -> None:
    safe_label = safe_ui_text(label, "\u0420\u0430\u0437\u0434\u0435\u043b")

    key = (ent_from.get() or "").strip()
    value = (ent_to.get() or "").strip()
    if not key:
        tab.owner._set_status(ui["excel_empty"].format(label=safe_label), ok=False)
        return

    for iid in tree.get_children():
        row_values = tree.item(iid, "values") or ()
        if row_values and str(row_values[0]).strip() == key:
            tree.item(iid, values=(key, value))
            tab.owner.mark_dirty(tab.TAB_ID)
            tab.owner._set_status(ui["updated"].format(label=safe_label, src=key, dst=value), ok=True)
            tab.save_file()
            return

    tree.insert("", "end", values=(key, value))
    tab.owner.mark_dirty(tab.TAB_ID)
    tab.owner._set_status(ui["added"].format(label=safe_label, src=key, dst=value), ok=True)
    tab.save_file()


def delete_selected_replacements(tab, label: str, tree, *, ui) -> None:
    safe_label = safe_ui_text(label, "\u0420\u0430\u0437\u0434\u0435\u043b")

    selected = tree.selection()
    if not selected:
        tab.owner._set_status(ui["nothing_selected"].format(label=safe_label), ok=False)
        return

    deleted = 0
    for iid in selected:
        tree.delete(iid)
        deleted += 1

    if deleted:
        tab.owner.mark_dirty(tab.TAB_ID)
        tab.owner._set_status(ui["deleted"].format(label=safe_label, count=deleted), ok=True)

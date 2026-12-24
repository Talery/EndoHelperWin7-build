from __future__ import annotations


def load_file(tab) -> None:
    filename = tab._selected_filename()
    label = tab._selected_label() or filename
    path, source_name = tab._resolve_existing_template_path(filename)
    tab.conclusion_aliases_by_section = tab._normalize_conclusion_aliases(
        tab._read_json(tab._conclusion_aliases_path())
    )
    tab.base_defaults_by_section = tab._load_base_defaults()

    tab.tpl_variants = tab._load_template_variants(path)
    if filename == "trachea.txt" and getattr(tab.owner, "_compact_dialog", False):
        from endohelper.core.exam_parameters import normalize_access

        tab.tpl_variants = normalize_access(tab.tpl_variants)
    keys = list(tab.tpl_variants.keys())
    keys_sorted = sorted([key for key in keys if key.lower() != "норма"], key=lambda value: value.lower())
    if "Норма" in tab.tpl_variants:
        tab.tpl_items_order = ["Норма"] + keys_sorted
    else:
        tab.tpl_items_order = sorted(keys, key=lambda value: value.lower())

    tab.lst.delete(0, "end")
    for key in tab.tpl_items_order:
        tab.lst.insert("end", key)

    tab.current_key = None
    tab._draft_title_by_key = {}
    tab.ent_title.delete(0, "end")
    tab.txt_body.delete("1.0", "end")
    tab.include_in_conclusion_var.set(False)
    default_base_var = getattr(tab, "default_base_var", None)
    if default_base_var is not None and hasattr(default_base_var, "set"):
        try:
            default_base_var.set(False)
        except Exception:
            pass

    if tab.tpl_items_order:
        tab._select_list_index(0)
        tab.on_select()

    tab.owner.clear_dirty(tab.TAB_ID)
    source_hint = ""
    if source_name and source_name != filename:
        source_hint = f" (legacy source: {source_name})"
    tab.owner._set_status(
        f"{label}: загружено вариантов: {len(tab.tpl_items_order)}{source_hint}",
        ok=True,
    )
    tab.owner.schedule_preview_refresh()


def format_txt(tab) -> str:
    chunks = []
    for key in tab.tpl_items_order:
        body = (tab.tpl_variants.get(key) or "").rstrip()
        chunks.append(f"{key} - {{\n{body}\n}}\n")
    return "\n".join(chunks).strip() + "\n"


def save_file(tab) -> None:
    tab.save_current(silent=True)

    filename = tab._selected_filename()
    label = tab._selected_label() or filename
    path = tab.owner._path(filename)
    try:
        tab._write_text(path, tab._format_txt())
        tab._write_json(tab._conclusion_aliases_path(), tab.conclusion_aliases_by_section)
        tab._persist_base_defaults()
        tab.owner.clear_dirty(tab.TAB_ID)
        tab.owner._set_status(f"{label}: файл сохранён (.bak создан).", ok=True)
    except Exception as exc:
        tab.owner._set_status(f"{label}: ошибка сохранения: {exc}", ok=False)


def stash_current_draft(tab) -> None:
    key = tab.current_key
    if not key or key not in tab.tpl_items_order:
        return
    try:
        title = tab.ent_title.get()
    except Exception:
        title = key
    tab._draft_title_by_key[key] = str(title or "")
    try:
        tab.tpl_variants[key] = (tab.txt_body.get("1.0", "end") or "").rstrip()
    except Exception:
        pass
    try:
        section = tab._selected_section()
        tab._set_variant_included_in_conclusion(
            section,
            key,
            bool(tab.include_in_conclusion_var.get()),
        )
        tab._set_variant_default_base(
            section,
            key,
            tab._default_base_checked(),
        )
    except Exception:
        pass


def on_select(tab) -> None:
    key = tab._selected_key()
    if not key:
        return
    tab._stash_current_draft()
    tab.current_key = key
    tab.reload_current()
    tab.owner._set_status(f"Выбран вариант: {key}", ok=True)
    tab.owner.schedule_preview_refresh()


def reload_current(tab) -> None:
    key = tab.current_key
    if not key:
        return
    section = tab._selected_section()
    title = tab._draft_title_by_key.get(key, key)
    tab.ent_title.delete(0, "end")
    tab.ent_title.insert(0, title)
    tab.txt_body.delete("1.0", "end")
    tab.txt_body.insert("1.0", tab.tpl_variants.get(key, ""))
    tab.include_in_conclusion_var.set(tab._is_variant_included_in_conclusion(section, key))
    default_base_var = getattr(tab, "default_base_var", None)
    if default_base_var is not None and hasattr(default_base_var, "set"):
        try:
            default_base_var.set(tab._is_variant_default_base(section, key))
        except Exception:
            pass
    tab.owner.schedule_preview_refresh()


def save_current(tab, silent: bool = False) -> None:
    old_key = tab.current_key
    if not old_key:
        return
    section = tab._selected_section()

    new_key = (tab.ent_title.get() or "").strip()
    body = (tab.txt_body.get("1.0", "end") or "").rstrip()

    if not new_key:
        if not silent:
            tab.owner._set_status("Название не может быть пустым.", ok=False)
        return

    if new_key != old_key:
        if new_key in tab.tpl_variants:
            if not silent:
                tab.owner._set_status("Такое название уже существует.", ok=False)
            return

        old_idx = tab._index_for_key(old_key)
        tab.tpl_variants[new_key] = tab.tpl_variants.pop(old_key, "")
        if old_idx >= 0:
            tab.tpl_items_order[old_idx] = new_key
        else:
            tab.tpl_items_order.append(new_key)
        tab._rename_conclusion_variant(section, old_key, new_key)
        tab._rename_base_default_variant(section, old_key, new_key)
        tab.current_key = new_key

        if old_idx >= 0:
            tab.lst.delete(old_idx)
            tab.lst.insert(old_idx, new_key)
            tab._select_list_index(old_idx)
        draft_title = tab._draft_title_by_key.pop(old_key, None)
        if draft_title is not None:
            tab._draft_title_by_key[new_key] = str(draft_title or "")

    tab.tpl_variants[tab.current_key] = body
    tab._draft_title_by_key[tab.current_key] = tab.current_key
    tab._set_variant_included_in_conclusion(
        section,
        tab.current_key,
        bool(tab.include_in_conclusion_var.get()),
    )
    tab._set_variant_default_base(
        section,
        tab.current_key,
        tab._default_base_checked(),
    )
    tab.owner.mark_dirty(tab.TAB_ID)
    if not silent:
        tab.owner._set_status(f"Вариант сохранён: {tab.current_key}", ok=True)


def add_variant(tab) -> None:
    tab._stash_current_draft()
    tab.save_current(silent=True)
    base = "Новый вариант"
    name = base
    index = 1
    while name in tab.tpl_variants:
        index += 1
        name = f"{base} {index}"

    tab.tpl_variants[name] = ""
    tab.tpl_items_order.append(name)

    tab.lst.insert("end", name)
    tab._select_list_index(len(tab.tpl_items_order) - 1)
    tab.on_select()
    tab.owner.mark_dirty(tab.TAB_ID)
    tab.owner._set_status(f"Добавлен вариант: {name}", ok=True)


def delete_variant(tab) -> None:
    key = tab._selected_key()
    if not key:
        return
    if len(tab.tpl_items_order) <= 1:
        tab.owner._set_status("Нельзя удалить последний вариант.", ok=False)
        return

    section = tab._selected_section()
    idx = tab._index_for_key(key)
    if idx < 0:
        return
    tab.tpl_variants.pop(key, None)
    tab._draft_title_by_key.pop(key, None)
    tab._set_variant_included_in_conclusion(section, key, False)
    tab.tpl_items_order = [item for item in tab.tpl_items_order if item != key]
    tab._drop_base_default_variant(section, key)
    tab.lst.delete(idx)

    new_idx = min(idx, len(tab.tpl_items_order) - 1)
    tab._select_list_index(new_idx)
    tab.on_select()
    tab.owner.mark_dirty(tab.TAB_ID)
    tab.owner._set_status(f"Удалён вариант: {key}", ok=True)

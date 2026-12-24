from __future__ import annotations

from endohelper.ui.editors.modules_tab_helpers import (
    default_patch_field,
    normalize_patch_op,
)
from endohelper.ui.editors.modules_tab_state_patches import (
    select_modules_list_index,
    update_current_patch_from_form,
)
from endohelper.ui.editors.tab_common import index_for_key


def save_current(tab, *, silent: bool = False) -> None:
    old_key = tab.current_key
    if not old_key:
        return

    update_current_patch_from_form(tab)

    new_key = (tab.ent_name.get() or "").strip()
    concl = (tab.ent_concl.get() or "").strip()

    if not new_key:
        if not silent:
            tab.owner._set_status(
                "\u041d\u0430\u0437\u0432\u0430\u043d\u0438\u0435 \u043c\u043e\u0434\u0443\u043b\u044f "
                "\u043d\u0435 \u043c\u043e\u0436\u0435\u0442 \u0431\u044b\u0442\u044c \u043f\u0443\u0441\u0442\u044b\u043c.",
                ok=False,
            )
        return
    if not tab.patches:
        if not silent:
            tab.owner._set_status(
                "\u041d\u0443\u0436\u043d\u043e \u0434\u043e\u0431\u0430\u0432\u0438\u0442\u044c \u0445\u043e\u0442\u044f "
                "\u0431\u044b \u043e\u0434\u043d\u043e \u043f\u043e\u043b\u0435 \u0432 \u043c\u043e\u0434\u0443\u043b\u044c.",
                ok=False,
            )
        return

    for patch in tab.patches:
        op_raw = str(patch.get("op") or "").strip()
        op = normalize_patch_op(op_raw)
        field = str(patch.get("field") or "").strip()
        if op_raw not in ("append_field", "set_field", "insert_text", "insert"):
            if not silent:
                tab.owner._set_status(
                    "\u041e\u043f\u0435\u0440\u0430\u0446\u0438\u044f \u0434\u043e\u043b\u0436\u043d\u0430 "
                    "\u0431\u044b\u0442\u044c append, set \u0438\u043b\u0438 insert.",
                    ok=False,
                )
            return
        patch["op"] = op
        if op != "insert_text" and not field:
            if not silent:
                tab.owner._set_status(
                    "\u041f\u043e\u043b\u0435 (field) \u043d\u0435 \u043c\u043e\u0436\u0435\u0442 "
                    "\u0431\u044b\u0442\u044c \u043f\u0443\u0441\u0442\u044b\u043c.",
                    ok=False,
                )
            return

    mods = tab.mod_data.get("modules", {})
    if not isinstance(mods, dict):
        tab.mod_data["modules"] = {}
        mods = tab.mod_data["modules"]

    if new_key != old_key:
        if new_key in mods:
            if not silent:
                tab.owner._set_status(
                    "\u041c\u043e\u0434\u0443\u043b\u044c \u0441 \u0442\u0430\u043a\u0438\u043c "
                    "\u043d\u0430\u0437\u0432\u0430\u043d\u0438\u0435\u043c \u0443\u0436\u0435 "
                    "\u0441\u0443\u0449\u0435\u0441\u0442\u0432\u0443\u0435\u0442.",
                    ok=False,
                )
            return
        old_idx = index_for_key(tab.mod_items_order, old_key)
        mods[new_key] = mods.pop(old_key)
        if old_idx >= 0:
            tab.mod_items_order[old_idx] = new_key
        else:
            tab.mod_items_order.append(new_key)
        tab.current_key = new_key

        if old_idx >= 0:
            tab.lst.delete(old_idx)
            tab.lst.insert(old_idx, new_key)
            select_modules_list_index(tab.lst, tab.mod_items_order, old_idx)
        draft = tab._draft_by_key.pop(old_key, None)
        if draft is not None:
            tab._draft_by_key[new_key] = draft

    mods[tab.current_key] = {
        "conclusion": concl,
        "patches": [dict(patch) for patch in tab.patches],
    }
    tab._rebuild_modules_dict_by_order()
    tab._draft_by_key[tab.current_key] = {
        "name": tab.current_key,
        "conclusion": concl,
        "patches": [dict(patch) for patch in tab.patches],
    }
    tab.owner.mark_dirty(tab.TAB_ID)
    if not silent:
        tab.owner._set_status(
            f"\u041c\u043e\u0434\u0443\u043b\u044c \u0441\u043e\u0445\u0440\u0430\u043d\u0451\u043d: {tab.current_key}",
            ok=True,
        )


def add_module(tab) -> None:
    tab._stash_current_draft()
    tab.save_current(silent=True)

    mods = tab.mod_data.get("modules", {})
    if not isinstance(mods, dict):
        tab.mod_data["modules"] = {}
        mods = tab.mod_data["modules"]

    base = "\u041d\u043e\u0432\u044b\u0439 \u043c\u043e\u0434\u0443\u043b\u044c"
    name = base
    index = 1
    while name in mods:
        index += 1
        name = f"{base} {index}"

    field = default_patch_field(tab.available_vars, fallback="MUCOSA")
    mods[name] = {
        "conclusion": "",
        "patches": [{"op": "append_field", "field": field, "value": ""}],
    }
    tab.mod_items_order.append(name)
    tab._rebuild_modules_dict_by_order()
    tab._sync_modules_list()

    idx = tab.mod_items_order.index(name)
    tab._select_list_index(idx)
    tab.on_select()

    tab.owner.mark_dirty(tab.TAB_ID)
    tab.owner._set_status(f"\u0414\u043e\u0431\u0430\u0432\u043b\u0435\u043d \u043c\u043e\u0434\u0443\u043b\u044c: {name}", ok=True)


def delete_module(tab) -> None:
    key = tab._selected_key() or tab.current_key
    if not key:
        tab.owner._set_status(
            "\u0421\u043d\u0430\u0447\u0430\u043b\u0430 \u0432\u044b\u0431\u0435\u0440\u0438 "
            "\u043c\u043e\u0434\u0443\u043b\u044c \u0434\u043b\u044f \u0443\u0434\u0430\u043b\u0435\u043d\u0438\u044f.",
            ok=False,
        )
        return

    mods = tab.mod_data.get("modules", {})
    if not isinstance(mods, dict):
        return
    if key not in mods:
        tab.owner._set_status(
            f"\u041c\u043e\u0434\u0443\u043b\u044c \u043d\u0435 \u043d\u0430\u0439\u0434\u0435\u043d: {key}",
            ok=False,
        )
        return

    idx = index_for_key(tab.mod_items_order, key)
    if idx < 0:
        return

    mods.pop(key, None)
    tab._draft_by_key.pop(key, None)
    tab.mod_items_order = [name for name in tab.mod_items_order if name != key]
    tab._rebuild_modules_dict_by_order()
    tab._sync_modules_list()

    if tab.mod_items_order:
        new_idx = min(idx, len(tab.mod_items_order) - 1)
        tab._select_list_index(new_idx)
        tab.on_select()
    else:
        tab.current_key = None
        tab._clear_form()
        try:
            tab.lst.selection_clear(0, "end")
        except Exception:
            pass
        tab.owner.schedule_preview_refresh()

    tab.owner.mark_dirty(tab.TAB_ID)
    tab.owner._set_status(f"\u0423\u0434\u0430\u043b\u0451\u043d \u043c\u043e\u0434\u0443\u043b\u044c: {key}", ok=True)


def move_selected_module(tab, offset: int) -> None:
    if not tab.mod_items_order:
        return
    key = tab._selected_key() or tab.current_key
    if not key:
        tab.owner._set_status(
            "\u0421\u043d\u0430\u0447\u0430\u043b\u0430 \u0432\u044b\u0431\u0435\u0440\u0438 "
            "\u043c\u043e\u0434\u0443\u043b\u044c \u0434\u043b\u044f \u043f\u0435\u0440\u0435\u043c\u0435\u0449\u0435\u043d\u0438\u044f.",
            ok=False,
        )
        return
    idx = index_for_key(tab.mod_items_order, key)
    if idx < 0:
        return
    target = idx + int(offset)
    if target < 0 or target >= len(tab.mod_items_order):
        return

    tab.mod_items_order[idx], tab.mod_items_order[target] = (
        tab.mod_items_order[target],
        tab.mod_items_order[idx],
    )
    tab._rebuild_modules_dict_by_order()
    tab._sync_modules_list()
    tab._select_list_index(target)
    tab.on_select()
    tab.owner.mark_dirty(tab.TAB_ID)
    tab.owner._set_status(
        f"\u041f\u043e\u0440\u044f\u0434\u043e\u043a \u043c\u043e\u0434\u0443\u043b\u0435\u0439 "
        f"\u043e\u0431\u043d\u043e\u0432\u043b\u0451\u043d: {key}",
        ok=True,
    )

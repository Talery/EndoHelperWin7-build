from __future__ import annotations

from typing import List, Optional, Sequence

from endohelper.ui.editors.modules_tab_helpers import (
    default_patch_field,
    ensure_patch_list,
    normalize_patch_op,
)
from endohelper.ui.editors.tab_common import (
    select_list_index,
    selected_list_key,
    sync_listbox,
)


def selected_key(lst, mod_items_order: Sequence[str], current_key: Optional[str]) -> Optional[str]:
    return selected_list_key(lst, mod_items_order, current_key)


def select_modules_list_index(lst, mod_items_order: Sequence[str], idx: int) -> None:
    select_list_index(lst, mod_items_order, idx)


def sync_modules_list(lst, mod_items_order: Sequence[str]) -> None:
    sync_listbox(lst, mod_items_order)


def on_module_file_selected(tab) -> None:
    tab.load_file()


def set_available_vars(tab, vars_list: List[str], *, ui) -> None:
    tab.available_vars = list(vars_list or [])
    tab.cmb_field.configure(values=tab.available_vars)
    if tab.available_vars:
        preview = ", ".join(tab.available_vars[:8])
        if len(tab.available_vars) > 8:
            preview += "..."
        tab.vars_label.configure(text=ui["vars_prefix"] + preview)
    else:
        tab.vars_label.configure(text=ui["vars_none"])


def clear_form(tab) -> None:
    tab.ent_name.delete(0, "end")
    tab.ent_concl.delete(0, "end")
    tab.op_var.set("append_field")
    tab.field_var.set("")
    tab.txt_value.delete("1.0", "end")
    tab.patches = []
    tab.current_patch_index = None
    if hasattr(tab, "lst_patches"):
        tab.lst_patches.delete(0, "end")
    sync_patch_form_state(tab)


def sync_patch_form_state(tab) -> None:
    op = normalize_patch_op(str(tab.op_var.get() or "").strip())
    if op != str(tab.op_var.get() or "").strip():
        tab.op_var.set(op)
    if op == "insert_text":
        tab.field_var.set("")
        try:
            tab.cmb_field.configure(state="disabled")
        except Exception:
            pass
    else:
        try:
            tab.cmb_field.configure(state="normal")
        except Exception:
            pass


def sync_patches_list(tab) -> None:
    if not hasattr(tab, "lst_patches"):
        return
    tab._suspend_patch_select = True
    tab.lst_patches.delete(0, "end")
    for patch in tab.patches:
        tab.lst_patches.insert("end", tab._patch_label(patch))
    if tab.current_patch_index is not None and tab.current_patch_index < len(tab.patches):
        tab.lst_patches.selection_set(tab.current_patch_index)
        tab.lst_patches.activate(tab.current_patch_index)
    tab._suspend_patch_select = False


def load_patch_to_form(tab, patch: dict) -> None:
    op = str(patch.get("op") or "append_field")
    if op == "insert":
        op = "insert_text"
    field = str(patch.get("field") or "")
    value = str(patch.get("value") or "")

    tab._suspend_patch_update = True
    tab.op_var.set(op if op in ("append_field", "set_field", "insert_text") else "append_field")
    tab.field_var.set(field)
    tab.txt_value.delete("1.0", "end")
    tab.txt_value.insert("1.0", value)
    tab._suspend_patch_update = False
    sync_patch_form_state(tab)


def update_current_patch_from_form(tab) -> None:
    if tab.current_patch_index is None or not tab.patches:
        return
    if tab.current_patch_index >= len(tab.patches):
        return

    patch = tab.patches[tab.current_patch_index]
    patch["op"] = str(tab.op_var.get() or "append_field").strip()
    if patch["op"] == "insert":
        patch["op"] = "insert_text"
    if patch["op"] == "insert_text":
        patch["field"] = ""
    else:
        patch["field"] = str(tab.field_var.get() or "").strip()
    patch["value"] = (tab.txt_value.get("1.0", "end") or "").rstrip()

    if hasattr(tab, "lst_patches") and tab.current_patch_index < tab.lst_patches.size():
        label = tab._patch_label(patch)
        current_label = tab.lst_patches.get(tab.current_patch_index)
        if label != current_label:
            tab._suspend_patch_select = True
            tab.lst_patches.delete(tab.current_patch_index)
            tab.lst_patches.insert(tab.current_patch_index, label)
            tab.lst_patches.selection_set(tab.current_patch_index)
            tab.lst_patches.activate(tab.current_patch_index)
            tab._suspend_patch_select = False


def on_patch_form_changed(tab, *_):
    if tab._suspend_patch_update:
        return
    sync_patch_form_state(tab)
    update_current_patch_from_form(tab)
    tab.owner.mark_dirty(tab.TAB_ID)


def on_patch_select(tab) -> None:
    if tab._suspend_patch_select:
        return
    sel = tab.lst_patches.curselection() if hasattr(tab, "lst_patches") else []
    if not sel:
        return

    update_current_patch_from_form(tab)
    idx = int(sel[0])
    if idx < 0 or idx >= len(tab.patches):
        return
    tab.current_patch_index = idx
    load_patch_to_form(tab, tab.patches[idx])
    tab.owner.schedule_preview_refresh()


def add_patch(tab) -> None:
    update_current_patch_from_form(tab)
    op = normalize_patch_op(str(tab.op_var.get() or "append_field").strip())

    field = (tab.field_var.get() or "").strip()
    if op == "insert_text":
        field = ""
    elif not field:
        field = default_patch_field(tab.available_vars, fallback="")

    patch = {"op": op, "field": field, "value": ""}
    tab.patches.append(patch)
    tab.current_patch_index = len(tab.patches) - 1
    sync_patches_list(tab)
    load_patch_to_form(tab, patch)
    tab.owner.mark_dirty(tab.TAB_ID)


def delete_patch(tab) -> None:
    if not tab.patches:
        return

    sel = tab.lst_patches.curselection() if hasattr(tab, "lst_patches") else []
    idx = int(sel[0]) if sel else (tab.current_patch_index or 0)
    if idx < 0 or idx >= len(tab.patches):
        return

    tab.patches.pop(idx)
    if not tab.patches:
        tab.patches = ensure_patch_list([], tab.available_vars, fallback_field="")
        idx = 0
    else:
        idx = min(idx, len(tab.patches) - 1)

    tab.current_patch_index = idx
    sync_patches_list(tab)
    load_patch_to_form(tab, tab.patches[idx])
    tab.owner.mark_dirty(tab.TAB_ID)

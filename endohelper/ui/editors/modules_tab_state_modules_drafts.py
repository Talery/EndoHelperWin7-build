from __future__ import annotations

from endohelper.ui.editors.modules_tab_helpers import ensure_patch_list
from endohelper.ui.editors.modules_tab_state_patches import (
    load_patch_to_form,
    sync_patches_list,
    update_current_patch_from_form,
)


def stash_current_draft(tab) -> None:
    key = tab.current_key
    if not key or key not in tab.mod_items_order:
        return
    try:
        update_current_patch_from_form(tab)
    except Exception:
        pass
    try:
        name = str(tab.ent_name.get() or "")
    except Exception:
        name = key
    try:
        conclusion = str(tab.ent_concl.get() or "")
    except Exception:
        conclusion = ""
    patches = [dict(p) for p in (tab.patches or []) if isinstance(p, dict)]
    tab._draft_by_key[key] = {
        "name": name,
        "conclusion": conclusion,
        "patches": patches,
    }


def reload_current(tab) -> None:
    key = tab.current_key
    if not key:
        return

    draft = tab._draft_by_key.get(key, {}) if isinstance(tab._draft_by_key, dict) else {}
    mods = tab.mod_data.get("modules", {}) or {}
    module_data = mods.get(key, {}) if isinstance(mods, dict) else {}
    if not isinstance(module_data, dict):
        module_data = {}

    if isinstance(draft, dict) and draft:
        name = str(draft.get("name") or key)
        conclusion = str(draft.get("conclusion") or "")
        patches = [dict(p) for p in (draft.get("patches") or []) if isinstance(p, dict)]
    else:
        name = key
        conclusion = str(module_data.get("conclusion") or "")
        patches = [dict(p) for p in (module_data.get("patches") or []) if isinstance(p, dict)]
    patches = ensure_patch_list(patches, tab.available_vars, fallback_field="")

    tab.ent_name.delete(0, "end")
    tab.ent_name.insert(0, name)
    tab.ent_concl.delete(0, "end")
    tab.ent_concl.insert(0, conclusion)

    tab.patches = patches
    tab.current_patch_index = 0 if tab.patches else None
    sync_patches_list(tab)
    load_patch_to_form(tab, tab.patches[0] if tab.patches else {})
    tab.owner.schedule_preview_refresh()


def on_select(tab) -> None:
    key = tab._selected_key()
    if not key:
        return
    tab._stash_current_draft()
    tab.current_key = key
    tab.reload_current()
    tab.owner._set_status(f"\u0412\u044b\u0431\u0440\u0430\u043d \u043c\u043e\u0434\u0443\u043b\u044c: {key}", ok=True)
    tab.owner.schedule_preview_refresh()

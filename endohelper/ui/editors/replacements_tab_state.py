from typing import Dict, Mapping

from endohelper.config.replacements_store import load_replacements, save_replacements


def load_map_to_tree(tree, mapping: Dict[str, str]) -> None:
    tree.delete(*tree.get_children())
    for key in sorted(mapping.keys(), key=lambda item: str(item).lower()):
        tree.insert("", "end", values=(key, mapping[key]))


def tree_to_map(tree) -> Dict[str, str]:
    result: Dict[str, str] = {}
    for iid in tree.get_children():
        values = tree.item(iid, "values") or ()
        if len(values) < 2:
            continue
        key = str(values[0]).strip()
        value = str(values[1]).strip()
        if key:
            result[key] = value
    return result


def collect_replacements_payload(tab) -> Dict[str, Dict[str, str]]:
    return {
        "device": tab._tree_to_map(tab.tab_device["tree"]),
        "doctor": tab._tree_to_map(tab.tab_doctor["tree"]),
        "nurse": tab._tree_to_map(tab.tab_nurse["tree"]),
    }


def build_replacements_preview_text(tab, *, category_titles: Mapping[str, str]) -> str:
    payload = tab._collect_payload()
    labels = (
        ("device", category_titles["device"]),
        ("doctor", category_titles["doctor"]),
        ("nurse", category_titles["nurse"]),
    )
    lines = []
    for key, title in labels:
        mapping = payload.get(key, {}) or {}
        lines.append(f"{title}: {len(mapping)}")
        for index, (src, dst) in enumerate(sorted(mapping.items(), key=lambda item: item[0].lower())):
            if index >= 6:
                lines.append("...")
                break
            lines.append(f"{src} -> {dst}")
        lines.append("")
    return "\n".join(lines).strip()


def load_replacements_file(tab, *, ui) -> None:
    device_map, doctor_map, nurse_map = load_replacements(tab.replacements_path)
    tab._load_map_to_tree(tab.tab_device["tree"], device_map)
    tab._load_map_to_tree(tab.tab_doctor["tree"], doctor_map)
    tab._load_map_to_tree(tab.tab_nurse["tree"], nurse_map)

    tab.owner.clear_dirty(tab.TAB_ID)
    file_name = tab._file_name()
    tab.owner._set_status(ui["loaded"].format(file_name=file_name), ok=True)
    tab.owner.schedule_preview_refresh()


def save_replacements_file(tab, *, ui) -> None:
    payload = tab._collect_payload()
    saved = save_replacements(
        payload["device"],
        payload["doctor"],
        payload["nurse"],
        tab.replacements_path,
    )
    if not saved:
        tab.owner._set_status("Не удалось сохранить replacements.json (ошибка записи).", ok=False)
        return
    tab.owner.clear_dirty(tab.TAB_ID)
    file_name = tab._file_name()
    tab.owner._set_status(ui["saved"].format(file_name=file_name), ok=True)
    tab.owner.schedule_preview_refresh()

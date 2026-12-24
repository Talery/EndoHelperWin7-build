"""Поиск шаблонов профиля в папке doc рядом с программой."""

import ntpath
import os
import re
from typing import Any, Dict, Mapping

from endohelper.core.services.profile_service import PROFILE_OPERATION, get_profile
from endohelper.engines.registry import is_supported_template_extension

_EXTENSIONS = (".docx", ".dotx", ".odt", ".doc", ".docm", ".dotm")


def _stem(value: str) -> str:
    return re.sub(r"[\s_-]+", "", value.casefold())


def resolve_doc_templates(app_dir: str, profile_id: str, settings: Mapping[str, Any]) -> Dict[str, Any]:
    """Дополнить настройки профиля, не записывая их на диск при поиске."""
    result = dict(settings)
    spec = get_profile(profile_id)
    name = _stem(spec.button_label)
    protocol = [name, "шаблон" + name, spec.profile_id]
    if spec.profile_id == PROFILE_OPERATION:
        # В стандартном комплекте операция.docx — пустой бланк без полей.
        protocol = ["шаблоноперация", "операция", spec.profile_id]
    names = {
        "template_path": protocol,
        "consent_template_path": ["согласие" + name, name + "согласие", "согласие"],
    }
    missing = {}
    for key in names:
        saved = str(settings.get(key) or "").strip()
        if saved:
            path = os.path.normpath(os.path.join(app_dir, saved))
            if os.path.isfile(path):
                result[key] = path
                continue
        missing[key] = ntpath.basename(saved).casefold()
    if not missing:
        return result

    try:
        with os.scandir(os.path.join(app_dir, "doc")) as entries:
            files = {entry.name.casefold(): entry.path for entry in entries
                     if not entry.name.startswith("~$") and is_supported_template_extension(entry.name)
                     and entry.is_file()}
    except OSError:
        return result

    for key, previous in missing.items():
        if previous in files:
            result[key] = files[previous]
            continue
        candidates = {}
        for filename, path in files.items():
            stem, ext = os.path.splitext(filename)
            stem = _stem(stem)
            if stem in names[key] and ext in _EXTENSIONS:
                rank = (names[key].index(stem), _EXTENSIONS.index(ext))
                candidates.setdefault(rank, []).append(path)
        if candidates:
            best = candidates[min(candidates)]
            if len(best) == 1:
                result[key] = best[0]
    return result


def template_initial_dir(app_dir: str, current: str) -> str:
    """Сохранить каталог выбранного файла или предложить локальные шаблоны."""
    if current and os.path.isfile(current):
        return os.path.dirname(os.path.abspath(current))
    doc = os.path.join(app_dir, "doc")
    if app_dir and os.path.isdir(doc):
        return doc
    parent = os.path.dirname(current)
    if parent and os.path.isdir(parent):
        return parent
    return app_dir if os.path.isdir(app_dir) else os.getcwd()

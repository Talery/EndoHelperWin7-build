"""Сопоставление форм профиля с модулями открытого протокола."""
from typing import Dict, List, Optional, Set, Tuple

from endohelper.core.finding_forms import FindingModule, decode_rows, render_rows
from endohelper.core.gastro_findings import ALL, ANTRUM, BODY
from endohelper.core.protocol_modules import ModuleDef


_ESOPHAGUS_POSITIONS = {
    "ВРВП": "NORM_LUMEN",
    "Неэрозивный эзофагит": "NORM_MUCOSA",
    "Эрозивный эзофагит": "NORM_MUCOSA",
    "ГПОД": "NORM_JUNCTION",
}


def _preserved_mucosa(app, names: list, defaults: dict) -> str:
    """Сохраняет норму только для отделов, не затронутых ни одной записью."""
    definitions = getattr(app, "stomach_modules", {})
    if not any(isinstance(definitions.get(name), FindingModule)
               and "NORM_MUCOSA" in definitions[name].form.get("omit_norm", ())
               for name in names):
        return ""
    sites = set()
    for name in names:
        for row in decode_rows(app.module_params["stomach"][name]):
            site = row.get("site")
            if not site or site in (ALL, "В желудке", "В теле и антральном отделе желудка"):
                return ""
            sites.add(site)
    body = BODY in sites or any("трети тела желудка" in site for site in sites)
    antrum = ANTRUM in sites or "В препилорическом отделе желудка" in sites
    if body and antrum:
        return ""
    if not body and not antrum:
        return defaults["NORM_MUCOSA"]
    return defaults.get("NORM_ANTRUM" if body else "NORM_BODY", "")


def place_findings(app, section: str, descriptions: Dict[str, str], text: str,
                   removed: Optional[List[dict]] = None) -> Tuple[str, str, Dict[str, int]]:
    """Возвращает основу с заменами, текст в конце отдела и позиции вставленных форм."""
    suffix = dict(descriptions)
    offsets = {}
    definitions = getattr(app, section + "_modules", {})
    defaults = getattr(app, "defaults_by_section", {}).get(section, {})
    inline = {}
    profile = getattr(app, "profile_var", None)
    if descriptions and profile and profile.get() == "gastroscopy":
        for name in descriptions:
            module = definitions.get(name)
            if not isinstance(module, FindingModule):
                continue
            omitted = module.form.get("omit_norm", ())
            if section == "esophagus":
                key = _ESOPHAGUS_POSITIONS.get(name)
            else:
                key = "NORM_MUCOSA" if "NORM_MUCOSA" in omitted else None
                stump = defaults.get("NORM_STUMP")
                if (section == "stomach" and "NORM_STUMP" in omitted
                        and stump and stump in text):
                    key = "NORM_STUMP"
                if key is None:
                    for norm_key in omitted:
                        phrase = defaults.get(norm_key)
                        if phrase and phrase in text:
                            key = norm_key
                            break
            if key and key in omitted:
                inline.setdefault(key, []).append(name)
    for name in descriptions:
        module = definitions.get(name)
        if not isinstance(module, FindingModule):
            continue
        for key in module.form.get("omit_norm", ()):
            if key in inline:
                continue
            phrase = defaults.get(key)
            if not phrase:
                continue
            before, found, after = text.partition(phrase)
            if (found and (not before or before.endswith((". ", "\n")))
                    and (not after or after[0].isspace())):
                if removed is not None:
                    # Отменяем снятие фраз в обратном порядке по соседнему предложению.
                    if before:
                        anchor = before.rstrip().rsplit(". ", 1)[-1]
                        removed.insert(0, {"old": " " + phrase, "prefix": anchor})
                    elif after:
                        removed.insert(0, {"old": phrase + " ", "suffix": after.lstrip().split(". ")[0]})
                text = " ".join(filter(None, (before.rstrip(), after.lstrip())))
    # Сначала снимаем остальные фразы нормы, чтобы позиции не сместились.
    matches = []
    for key, names in inline.items():
        phrase = defaults.get(key)
        if not phrase or text.count(phrase) != 1:
            # При ручной правке слизистой оставляем её и вставляем находки перед привратником.
            anchor = defaults.get("NORM_PYLORUS" if section == "stomach" else "NORM_PAPILLA")
            if (section != "esophagus" and key == "NORM_MUCOSA" and anchor
                    and text.count(anchor) == 1 and not (phrase and phrase in text)):
                matches.append((text.index(anchor), "", names, ""))
            continue
        before, _, after = text.partition(phrase)
        if ((not before or before.endswith((". ", "\n")))
                and (not after or after[0].isspace())):
            preserved = ""
            if section == "stomach" and key == "NORM_MUCOSA":
                preserved = _preserved_mucosa(app, names, defaults)
            matches.append((len(before), phrase, names, preserved))
    shift = 0
    for position, phrase, names, preserved in sorted(matches):
        start = position + shift
        replacement = " ".join(descriptions[name] for name in names)
        if preserved:
            replacement = preserved + " " + replacement
        if not phrase:
            replacement += " "
        if removed is not None:
            removed.insert(0, {"old": phrase, "new": replacement})
        text = text[:start] + replacement + text[start + len(phrase):]
        shift += len(replacement) - len(phrase)
        if preserved:
            start += len(preserved) + 1
        for name in names:
            offsets[name] = start
            start += len(suffix.pop(name)) + 1
    return text, " ".join(suffix.values()), offsets


def reserved_module_names(definitions: Dict[str, ModuleDef]) -> Set[str]:
    """Имена обычных модулей нельзя занимать пользовательскими формами."""
    return {name for name, md in definitions.items() if not isinstance(md, FindingModule)}


def rebuild_finding_modules(app, forms: dict) -> None:
    """Обновляет только определения находок, не меняя ручной текст и значения."""
    for section in app._sections():
        attr = section + "_modules"
        current = getattr(app, attr)
        ordinary = {name: md for name, md in current.items() if not isinstance(md, FindingModule)}
        reserved = {name.casefold() for name in ordinary}
        for name, form in forms.get(section, {}).items():
            if name.casefold() not in reserved:
                ordinary[name] = FindingModule(name, "", [], form)
        setattr(app, attr, ordinary)


def split_findings(app, section: str, selected: list) -> Tuple[List[str], Dict[str, str]]:
    """Отделяет готовый текст форм от модулей, изменяющих базу отдела."""
    definitions = getattr(app, section + "_modules", {})
    regular, descriptions = [], {}
    for name in selected:
        module = definitions.get(name)
        if isinstance(module, FindingModule):
            params = app.module_params.get(section, {}).get(name, {})
            description, _ = render_rows(module.form, params)
            if description:
                descriptions[name] = description
        else:
            regular.append(name)
    return regular, descriptions

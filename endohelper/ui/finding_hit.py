"""Определение находки по позиции в тексте отдела на момент щелчка."""
from difflib import SequenceMatcher
from typing import Any, Optional, Tuple

from endohelper.core.finding_forms import FindingModule, decode_rows, render_row
from endohelper.core.smart_protocol import erosion_text, structured
from endohelper.ui.finding_forms_bridge import place_findings


def finding_at(app: Any, section: str, offset: int) -> Optional[Tuple[str, int]]:
    """Возвращает имя активной находки и индекс записи для позиции текста."""
    if not isinstance(section, str) or not isinstance(offset, int) or offset < 0:
        return None
    try:
        text = str(app.protocol_get_section_text(section) or "")
        if offset >= len(text):
            return None
        selected = list(app._selected_modules_list(section) or [])
        if not selected or app.protocol_is_section_manual_override(section):
            return None
        definitions = getattr(app, section + "_modules")
        params = app.module_params.get(section, {})
        editable = app.module_param_vars.get(section, {})
        build = app.protocol_build_section_text
        auto = str(build(section) or "")
        if auto != text:
            return None
        profile = app.profile_var.get()
        erosions = []
        erosion_names = set()
        for name in selected:
            definition = definitions.get(name)
            if isinstance(definition, FindingModule):
                continue
            values = params.get(name, {}) or {}
            if (app._compact and profile == "gastroscopy" and values.get("site")
                    and values.get("count") and structured(section, name, definition)):
                erosion_names.add(name)
                erosions.append((name, 0, erosion_text(values)))
        findings = []
        finding_names = set()
        descriptions = {}
        for name in selected:
            definition = definitions.get(name)
            if not isinstance(definition, FindingModule):
                continue
            finding_names.add(name)
            rows = decode_rows(params.get(name, {}) or {})
            parts = []
            for index, row in enumerate(rows):
                description, _ = render_row(definition.form, row)
                if description:
                    findings.append((name, index, description))
                    parts.append(description)
            if parts:
                descriptions[name] = " ".join(parts)
        base_names = [name for name in selected
                      if name not in finding_names and name not in erosion_names]
        base = str(build(section, selected_modules=base_names) or "")
        base, _, offsets = place_findings(app, section, descriptions, base)
        items = erosions + [item for item in findings if item[0] not in offsets]
        if " ".join([base] + [item[2] for item in items]).strip() != text:
            return None
        for name, index, fragment in findings:
            if name in offsets:
                start = offsets[name]
                if start <= offset < start + len(fragment):
                    return name, index
                offsets[name] += len(fragment) + 1
        # Суффикс строится в порядке записей. Считаем от конца, включая одинаковые фразы.
        end = len(text)
        for name, index, fragment in reversed(items):
            start = end - len(fragment)
            if not text.startswith(fragment, start):
                return None
            if start <= offset < end:
                return name, index
            end = start - 1
        if offset >= len(base) or len(base) > 3500:
            return None
        matches = []
        for name in base_names:
            if not editable.get(name):
                continue
            try:
                without = build(section, selected_modules=[n for n in base_names if n != name])
                without, _, _ = place_findings(app, section, descriptions, without)
            except ValueError:
                # После исключения модуля точная замена может стать недоступной.
                continue
            changes = SequenceMatcher(None, without, base).get_opcodes()
            if any(op in ("insert", "replace") and lo <= offset < hi for op, _, _, lo, hi in changes):
                matches.append((name, 0))
        return matches[0] if len(matches) == 1 else None
    except ValueError:
        # Во время незавершённого ввода оставляем штатное выделение слова.
        return None

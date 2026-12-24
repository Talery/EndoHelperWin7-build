"""Проверка, хранение и подстановка полей находок Compact."""
import json
import os
import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from endohelper.config.atomic_io import atomic_write_json
from endohelper.core.gastro_findings import EROSION_BEDS, KIMURA, add_gastro_fields
from endohelper.core.protocol_modules import ModuleDef

SECTIONS = ("esophagus", "stomach", "duodenum")
LA_EXTENTS = (
    "не распространяется между вершинами соседних складок",
    "распространяется между вершинами соседних складок и занимает менее 75% окружности пищевода",
    "занимает 75% окружности пищевода или более",
)
LEGACY_LA_EXTENTS = (
    "без перехода между вершинами складок",
    "переход между вершинами складок, менее 75% окружности",
    "поражение 75% окружности или более",
)


@dataclass
class FindingModule(ModuleDef):
    form: Dict[str, Any]


def encode_rows(rows: List[Dict[str, str]]) -> str:
    return json.dumps(rows, ensure_ascii=False)


def decode_rows(params: Dict[str, Any]) -> List[Dict[str, str]]:
    raw = params.get("__rows") if isinstance(params, dict) else None
    if not raw:
        return []
    try:
        rows = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Параметр __rows: некорректный JSON") from exc
    if not isinstance(rows, list) or any(
            not isinstance(row, dict) or
            any(not isinstance(k, str) or not isinstance(v, str)
                for k, v in row.items()) for row in rows):
        raise ValueError("Параметр __rows должен быть списком словарей строк")
    return rows


def _read_file(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as stream:
            data = json.load(stream)
    except FileNotFoundError:
        return {"version": 1, "profiles": {}}
    except json.JSONDecodeError as exc:
        raise ValueError("Файл finding_forms.json повреждён") from exc
    if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("profiles"), dict):
        raise ValueError("Неизвестный формат finding_forms.json")
    return data


def _validate_profile(profile: dict) -> None:
    if not isinstance(profile, dict):
        raise ValueError("Профиль находок повреждён")
    for section, items in profile.items():
        if section not in SECTIONS or not isinstance(items, dict):
            raise ValueError("Недопустимый отдел для находки")
        names = set()
        for name, form in items.items():
            if (not isinstance(name, str) or not name or name != name.strip()
                    or name.casefold() in names or any(ch in name for ch in "[]{}\r\n")):
                raise ValueError("Проверьте названия находок и исключите повторы и скобки.")
            names.add(name.casefold())
            validate_form(form)


def _with_colon_defaults(forms: dict, reserved: dict) -> dict:
    from endohelper.core.colon_findings import colon_forms

    merged = {section: dict(items) for section, items in forms.items()}
    for section, items in colon_forms().items():
        target = merged.setdefault(section, {})
        names = {name.casefold() for name in target}
        names.update(name.casefold() for name in reserved.get(section, ()))
        for name, form in items.items():
            if name.casefold() not in names:
                target[name] = form
                names.add(name.casefold())
    return merged


def load_forms(texts_dir: str, profile_id: str, *, reserved: Optional[dict] = None) -> dict:
    """Читает определения для одного профиля без данных исследования."""
    data = _read_file(os.path.join(texts_dir, "finding_forms.json"))
    forms = data["profiles"].get(profile_id, {})
    _validate_profile(forms)
    if profile_id == "colonoscopy" and data.get("colon_defaults_v1") is not True:
        forms = _with_colon_defaults(forms, reserved or {})
        _validate_profile(forms)
    return forms


def save_forms(texts_dir: str, profile_id: str, forms: dict) -> None:
    """Проверяет и атомарно сохраняет формы, сохраняя остальные профили."""
    _validate_profile(forms)
    path = os.path.join(texts_dir, "finding_forms.json")
    data = _read_file(path)
    _validate_profile(data["profiles"].get(profile_id, {}))
    data["profiles"][profile_id] = forms
    if profile_id == "colonoscopy":
        data["colon_defaults_v1"] = True
    atomic_write_json(path, data)


def validate_form(form: dict) -> None:
    """Проверяет структуру формы и шаблоны, иначе бросает ValueError."""
    if not isinstance(form, dict):
        raise ValueError("Форма должна быть словарём.")
    extra = set(form) - {"fields", "description", "conclusion", "omit_norm", "grading"}
    if extra:
        raise ValueError("Неизвестные ключи формы: {}.".format(", ".join(sorted(map(str, extra)))))

    description = form.get("description")
    if not isinstance(description, str) or not description.strip():
        raise ValueError("Описание формы обязательно и должно быть непустой строкой.")

    conclusion = form.get("conclusion", "")
    if not isinstance(conclusion, str):
        raise ValueError("Заключение формы должно быть строкой.")

    fields_list = form.get("fields")
    if not isinstance(fields_list, list) or not fields_list:
        raise ValueError("Добавьте хотя бы одно поле.")

    key_re = re.compile(r"^[A-Za-zА-Яа-яЁё][A-Za-zА-Яа-яЁё0-9_]*$")
    allowed_types = ("choice", "number", "text", "check")
    allowed_keys = {"key", "label", "type", "options", "required"}
    fields = {}
    for index, field in enumerate(fields_list, 1):
        if not isinstance(field, dict):
            raise ValueError("Поле №{} должно быть словарём.".format(index))
        extra = set(field) - allowed_keys
        if extra:
            raise ValueError(
                "Поле №{} содержит неизвестные ключи: {}.".format(
                    index, ", ".join(sorted(map(str, extra)))
                )
            )

        key = field.get("key")
        if not isinstance(key, str) or not key_re.fullmatch(key):
            raise ValueError(
                "Ключ поля №{} должен начинаться с буквы и содержать только буквы, цифры и _.".format(index)
            )
        if key in fields:
            raise ValueError("Ключ поля «{}» повторяется.".format(key))

        label = field.get("label")
        if not isinstance(label, str) or not label.strip():
            raise ValueError("Название поля «{}» должно быть непустой строкой.".format(key))

        ftype = field.get("type")
        if not isinstance(ftype, str) or ftype not in allowed_types:
            raise ValueError("Неизвестный тип поля «{}».".format(key))

        if "required" in field and not isinstance(field["required"], bool):
            raise ValueError("Признак обязательности поля «{}» должен быть логическим.".format(key))

        if ftype == "choice":
            options = field.get("options")
            if not isinstance(options, list) or not options:
                raise ValueError("Для поля выбора «{}» нужен непустой список вариантов.".format(key))
            seen = set()
            for option in options:
                if not isinstance(option, str) or not option.strip():
                    raise ValueError("Варианты поля «{}» должны быть непустыми строками.".format(key))
                if option in seen:
                    raise ValueError("Вариант «{}» поля «{}» повторяется.".format(option, key))
                seen.add(option)
        elif "options" in field:
            raise ValueError("Ключ options допустим только у поля типа choice («{}»).".format(key))

        fields[key] = field

    omitted = form.get("omit_norm", [])
    if not isinstance(omitted, list) or any(
            not isinstance(k, str) or not re.fullmatch(r"NORM_[A-Z0-9_]+", k) for k in omitted):
        raise ValueError("Для исключения фраз нормы нужен список ключей NORM_…")
    if "grading" in form:
        _check_grading(form["grading"], fields)
        fields["grade"] = {"type": "text"}
    add_gastro_fields(form, fields, {})
    _render(description, fields, {})
    _render(conclusion, fields, {})


def _check_grading(rule: str, fields: dict) -> None:
    if rule not in ("la", "varices", "kimura", "erosions") or "grade" in fields:
        raise ValueError("Проверьте правило расчёта. Поле grade заполняется автоматически.")
    if rule in ("kimura", "erosions"):
        key = "extent" if rule == "kimura" else "bed"
        field = fields.get(key, {})
        if (field.get("type") != "choice" or not field.get("options")
                or (rule == "kimura" and not field.get("required"))):
            raise ValueError(
                f"Для расчёта в поле {key} нужен список вариантов"
                + (" и обязательный выбор." if rule == "kimura" else "."))
        return
    unit = _size_unit(rule, fields)
    size = fields.get(unit, {})
    if size.get("type") != "number" or not size.get("required"):
        raise ValueError(f"Для расчёта степени нужно обязательное числовое поле {unit}.")
    if rule == "la":
        extent = fields.get("extent", {})
        if (extent.get("type") != "choice" or not extent.get("required")
                or not extent.get("options")):
            raise ValueError("Для LA нужно обязательное поле выбора extent с вариантами.")


def _size_unit(rule: str, fields: dict) -> str:
    # Старые формы ВРВП задают диаметр в миллиметрах.
    return "cm" if rule == "varices" and "mm" not in fields else "mm"


def _kimura_grade(option: str) -> str:
    if option in KIMURA:
        return KIMURA[option][0]
    match = re.search(r"\b([CO])\s*[-–—]?\s*(\d)\b", option, re.I)
    if match:
        return f"{match.group(1).upper()}-{match.group(2)}"
    low = option.casefold()
    if "переход" in low or ("мал" in low and "кривизн" in low and "передн" in low):
        return "O-1"
    if "антральн" in low:
        return "C-1"
    if "дистальн" in low or "нижн" in low:
        return "C-2"
    if "проксимальн" in low or "верхн" in low:
        return "C-3"
    if "передн" in low:
        return "O-2"
    if "больш" in low:
        return "O-3"
    return option


def _la_grade(extent: str, fields: dict, size: Decimal) -> str:
    if extent in (LA_EXTENTS[0], LEGACY_LA_EXTENTS[0]):
        return "A" if size <= 5 else "B"
    if extent in (LA_EXTENTS[1], LEGACY_LA_EXTENTS[1]):
        return "C"
    if extent in (LA_EXTENTS[2], LEGACY_LA_EXTENTS[2]):
        return "D"
    low = extent.casefold()
    if "не распространяется" in low or "без перехода" in low:
        return "A" if size <= 5 else "B"
    if "тотальн" in low or "циркулярн" in low:
        return "D"
    if "75" in low:
        if "менее" in low and "более" not in low and "свыше" not in low:
            return "C"
        return "D"
    if "переход" in low or "распространяется" in low or "менее" in low:
        return "C"
    options = fields.get("extent", {}).get("options", [])
    if extent in options:
        index = options.index(extent)
        if index == 0:
            return "A" if size <= 5 else "B"
        if len(options) > 1 and index == len(options) - 1:
            return "D"
    return "C"


def _grade(rule: str, values: dict, fields: Optional[dict] = None) -> str:
    fields = fields or {}
    if rule == "kimura":
        extent = values.get("extent", "")
        return _kimura_grade(extent) if extent else ""
    if rule == "erosions":
        bed = values.get("bed", "")
        if not bed:
            return "Эрозивная"
        if bed in EROSION_BEDS:
            return EROSION_BEDS[bed]
        low = bed.casefold()
        if any(token in low for token in ("гематин", "геморраг", "кров")):
            return "Геморрагическая"
        return "Эрозивная"
    unit = _size_unit(rule, values)
    raw_size = values.get(unit, "")
    if not raw_size:
        return ""
    size = Decimal(str(raw_size).replace(",", "."))
    if unit == "cm":
        size *= 10
    if size <= 0:
        raise ValueError("Укажите положительный размер в сантиметрах." if unit == "cm"
                         else "Укажите положительный размер в миллиметрах.")
    if rule == "varices":
        return "I" if size < 5 else "II" if size <= 10 else "III"
    extent = values.get("extent", "")
    if not extent:
        raise ValueError("Укажите распространение дефекта.")
    return _la_grade(extent, fields, size)


def _render(template: str, fields: dict, values: dict) -> str:
    key_re = r"[A-Za-zА-Яа-яЁё][A-Za-zА-Яа-яЁё0-9_]*"

    def field(key: str) -> dict:
        if not re.fullmatch(key_re, key):
            raise ValueError(f"Некорректный ключ поля: {key!r}")
        if key not in fields:
            raise ValueError(f"Неизвестное поле: {key}")
        return fields[key]

    def value(key: str) -> str:
        v = values.get(key, "")
        return "" if v is None else str(v)

    def plural(v: str, one: str, few: str, many: str) -> str:
        s = v.strip().replace(",", ".")
        if not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", s):
            raise ValueError(f"Некорректное число для склонения: {v!r}")
        if "." in s:
            whole, frac = s.split(".", 1)
            if any(ch != "0" for ch in frac):
                return few
        else:
            whole = s
        n = int(whole.lstrip("+-")[-2:])
        if n % 100 in (11, 12, 13, 14):
            return many
        if n % 10 == 1:
            return one
        if n % 10 in (2, 3, 4):
            return few
        return many

    out = []
    buf = out
    parent = None
    cond_key = None
    cond_on = False
    last = 0

    for m in re.finditer(r"\[([^\[\]]*)\]|([\[\]])", template):
        buf.append(template[last:m.start()])
        last = m.end()
        if m.group(2):
            raise ValueError("Некорректная скобка в шаблоне")
        tag = m.group(1)
        if tag.startswith("?"):
            key = tag[1:]
            fld = field(key)
            if cond_key is not None:
                raise ValueError("Вложенные условия не поддерживаются")
            parent = buf
            buf = []
            cond_key = key
            val = value(key)
            cond_on = val == "1" if fld.get("type") == "check" else val != ""
        elif tag.startswith("/"):
            key = tag[1:]
            if cond_key is None or key != cond_key:
                raise ValueError(f"Некорректное закрытие условия: {tag!r}")
            body = "".join(buf)
            buf = parent
            parent = None
            if cond_on:
                buf.append(body)
            cond_key = None
            cond_on = False
        elif "|" in tag:
            parts = tag.split("|")
            if len(parts) != 4 or any(p == "" for p in parts[1:]):
                raise ValueError(f"Некорректный тег склонения: {tag!r}")
            fld = field(parts[0])
            if fld.get("type") != "number":
                raise ValueError("Склонение допустимо только для числового поля")
            v = value(parts[0])
            if v != "":
                buf.append(v + " " + plural(v, parts[1], parts[2], parts[3]))
        else:
            fld = field(tag)
            v = value(tag)
            if fld.get("type") == "check":
                if v == "1":
                    buf.append(str(fld.get("label", "")))
            else:
                buf.append(v)

    buf.append(template[last:])
    if cond_key is not None:
        raise ValueError(f"Не закрыто условие: {cond_key}")
    return "".join(out).strip()


def render_row(form: dict, values: dict, *, preview: bool = False) -> Tuple[str, str]:
    if not isinstance(values, dict):
        raise ValueError("Значения строки должны быть словарём")
    fields = {f["key"]: f for f in form["fields"]}
    for key in values:
        if key not in fields:
            raise ValueError("Неизвестное поле: %s" % key)
    vals = {}
    for f in form["fields"]:
        key = f["key"]
        label = f.get("label", key)
        raw = values.get(key, "")
        if not isinstance(raw, str):
            raise ValueError("Значение поля «%s» должно быть строкой" % label)
        typ = f.get("type")
        val = raw.strip()
        if typ == "choice":
            if raw and raw not in f.get("options", []):
                raise ValueError("Недопустимое значение поля «%s»" % label)
            empty = not raw
        elif typ == "check":
            if raw not in ("", "1"):
                raise ValueError("Флажок «%s» должен иметь значение 1 или быть пустым" % label)
            empty = raw != "1"
        elif typ == "number":
            if val and not re.fullmatch(r"[+-]?[0-9]+(?:[.,][0-9]+)?", val):
                raise ValueError("Поле «%s» должно быть числом" % label)
            empty = not val
        elif typ == "text":
            empty = not val
        else:
            raise ValueError("Неизвестный тип поля «%s»" % label)
        if f.get("required") and empty and not preview:
            raise ValueError("Не заполнено обязательное поле «%s»" % label)
        vals[key] = val
    if "grading" in form:
        _check_grading(form["grading"], fields)
        fields["grade"] = {"type": "text"}
        rule = form["grading"]
        if rule in ("la", "varices"):
            unit = _size_unit(rule, fields)
            vals[unit] = vals[unit].replace(".", ",").lstrip("+")
            vals["grade"] = _grade(rule, vals, fields) if vals[unit] else ""
        else:
            vals["grade"] = _grade(rule, vals, fields)
    add_gastro_fields(form, fields, vals)
    if vals.get("cm") and "NORM_JUNCTION" in form.get("omit_norm", ()):
        from endohelper.core.smart_protocol import numeric_cm

        distance = numeric_cm(vals["cm"])
        if not distance:
            raise ValueError("Укажите положительное расстояние в сантиметрах.")
        vals["cm"] = distance
    if "amount" in vals and "cm" in vals and "note" in vals:
        from endohelper.core.colon_findings import normalize_colon_fields

        normalize_colon_fields(form, vals)
    desc = _render(form.get("description", ""), fields, vals)
    concl = _render(form.get("conclusion", ""), fields, vals)
    if not preview and not desc.strip():
        raise ValueError("Описание не должно быть пустым")
    return desc, concl


def render_rows(form: dict, params: dict) -> Tuple[str, str]:
    rows = decode_rows(params)
    if not rows:
        return "", ""
    descriptions = []
    conclusions = []
    highest = ""
    for row in rows:
        desc, concl = render_row(form, row)
        if desc:
            descriptions.append(desc)
        if form.get("grading"):
            # У нескольких очагов одно заключение по наиболее тяжёлому поражению.
            field_map = {f["key"]: f for f in form.get("fields", [])}
            grade = _grade(form["grading"], row, field_map)
            if form["grading"] == "erosions":
                grade = "2" if grade == "Геморрагическая" else "1"
            if grade > highest:
                highest = grade
                conclusions = [concl]
        elif concl and (not conclusions or "[" in form["conclusion"]
                        or form.get("omit_norm") != ["NORM_MUCOSA"]):
            # Фиксированное заключение относится сразу ко всем локализациям.
            conclusions.append(concl)
    return " ".join(descriptions), " ".join(conclusions)

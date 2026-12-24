"""Параметры осмотра, неполный осмотр и исправление штатного текста доступа через ТСТ."""
import json
import os
from typing import Any, List, Tuple

from endohelper.config.atomic_io import atomic_write_json
from endohelper.core.finding_forms import SECTIONS, render_row, validate_form

ACTIONS = ("append", "paragraph", "phrase", "conclusion")
OLD_ACCESS = ("Под м/а S.Lidocaini 2%-16,0 трансназально проведена бронхоскопия. "
              "Голосовая щель треугольной формы, участвует в акте дыхания. Трахея свободная.")
NEW_ACCESS = "Бронхоскопия проведена через ТСТ. Трахея свободная."


def _read_file(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as stream:
            data = json.load(stream)
    except FileNotFoundError:
        return {"version": 1, "profiles": {}}
    except json.JSONDecodeError as exc:
        raise ValueError("Файл exam_parameters.json повреждён") from exc
    if (not isinstance(data, dict) or data.get("version") != 1
            or not isinstance(data.get("profiles"), dict)):
        raise ValueError("Неизвестный формат exam_parameters.json")
    return data


def _validate_profile(profile: dict) -> None:
    if not isinstance(profile, dict):
        raise ValueError("Профиль параметров повреждён")
    for section, items in profile.items():
        if section not in SECTIONS or not isinstance(items, dict):
            raise ValueError("Недопустимый отдел для параметра")
        names = set()
        for name, form in items.items():
            if (not isinstance(name, str) or not name or name != name.strip()
                    or name.startswith("__") or name.casefold() in names
                    or any(ch in name for ch in "[]{}\r\n")):
                raise ValueError("Проверьте названия параметров: запрещены __*, повторы и скобки.")
            names.add(name.casefold())
            validate_parameter(form)


def load_parameters(texts_dir: str, profile_id: str) -> dict:
    """Читает определения параметров профиля, не создавая файл."""
    data = _read_file(os.path.join(texts_dir, "exam_parameters.json"))
    forms = data["profiles"].get(profile_id, {})
    _validate_profile(forms)
    return forms


def save_parameters(texts_dir: str, profile_id: str, forms: dict) -> None:
    """Проверяет и атомарно сохраняет параметры, сохраняя чужие профили."""
    _validate_profile(forms)
    path = os.path.join(texts_dir, "exam_parameters.json")
    data = _read_file(path)
    _validate_profile(data["profiles"].get(profile_id, {}))
    data["profiles"][profile_id] = forms
    atomic_write_json(path, data)


def validate_parameter(form: dict) -> None:
    """Проверяет форму параметра осмотра."""
    if not isinstance(form, dict):
        raise ValueError("Параметр должен быть словарём.")
    extra = set(form) - {"fields", "description", "conclusion", "action", "target"}
    if extra:
        raise ValueError("Неизвестные ключи параметра: {}.".format(", ".join(sorted(map(str, extra)))))
    action = form.get("action")
    if action not in ACTIONS:
        raise ValueError("Неизвестное действие параметра.")
    if "target" in form and action != "phrase":
        raise ValueError("Ключ target допустим только для действия phrase.")
    if action == "phrase":
        target = form.get("target")
        if not isinstance(target, str) or not target.strip():
            raise ValueError("Укажите исходную фразу для замены.")
    description = form.get("description", "")
    if action == "conclusion":
        if not isinstance(description, str):
            raise ValueError("Описание параметра должно быть строкой.")
        conclusion = form.get("conclusion")
        if not isinstance(conclusion, str) or not conclusion.strip():
            raise ValueError("Заполните шаблон заключения.")
    clean = {key: form[key] for key in ("fields", "description", "conclusion") if key in form}
    if action == "conclusion":
        clean["description"] = form["conclusion"]
    validate_form(clean)
    fields = form.get("fields")
    if (not isinstance(fields, list) or not fields or not isinstance(fields[0], dict)
            or fields[0].get("type") not in ("check", "choice")):
        raise ValueError("Первое поле параметра должно быть флажком или выбором.")


def render_parameter(form: dict, values: dict, *, preview: bool = False) -> Tuple[str, str]:
    """Возвращает описание и заключение параметра по значениям экземпляра."""
    validate_parameter(form)
    if not preview and (not isinstance(values, dict) or not values.get(form["fields"][0]["key"])):
        raise ValueError("Выберите значение параметра.")
    if form["action"] == "conclusion":
        _, conclusion = render_row(dict(form, description=form["conclusion"]), values, preview=preview)
        return "", conclusion
    description, conclusion = render_row(form, values, preview=preview)
    return description, conclusion


def _exam_map(params: dict, state_key: str = "__exam__") -> dict:
    if not isinstance(params, dict):
        raise ValueError("Параметры раздела должны быть словарём")
    exam = params.get(state_key, {})
    if not isinstance(exam, dict):
        raise ValueError("Параметр %s повреждён" % state_key)
    return exam


def active_parameters(forms: dict, params: dict, state_key: str = "__exam__") -> List[Tuple[dict, dict]]:
    """Возвращает активные параметры раздела в порядке определений формы."""
    if not isinstance(forms, dict):
        raise ValueError("Формы параметров должны быть словарём")
    exam = _exam_map(params, state_key)
    for name in exam:
        if name != "__incomplete__" and name not in forms:
            raise ValueError("Неизвестный параметр черновика: %s" % name)
    active = []
    for name, form in forms.items():
        if name not in exam:
            continue
        raw = exam[name]
        if not isinstance(raw, str):
            raise ValueError("Значение параметра «%s» должно быть строкой JSON" % name)
        try:
            values = json.loads(raw)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("Параметр «%s»: некорректный JSON" % name) from exc
        if not isinstance(values, dict):
            raise ValueError("Значение параметра «%s» должно быть словарём" % name)
        render_parameter(form, values)
        active.append((form, values))
    return active


def _replace_paragraph(text: str, value: str) -> str:
    if "\n\n" in text:
        rest = text.split("\n\n", 1)[1]
        return value + ("\n\n" + rest if rest.strip() else "")
    return value


def apply_parameters(text: str, forms: dict, params: dict, state_key: str = "__exam__") -> Tuple[str, str]:
    """Применяет активные параметры к готовому основному тексту и заключению."""
    if not isinstance(text, str):
        raise ValueError("Основной текст должен быть строкой")
    paragraphs = []
    phrases = []
    appends = []
    conclusions = []
    for form, values in active_parameters(forms, params, state_key):
        description, conclusion = render_parameter(form, values)
        if conclusion.strip():
            conclusions.append(conclusion)
        action = form.get("action")
        if action == "paragraph":
            paragraphs.append(description)
        elif action == "phrase":
            phrases.append((form.get("target"), description))
        elif action == "append" and description.strip():
            appends.append(description)
    if len(paragraphs) > 1:
        raise ValueError("Активно более одного параметра замены абзаца")
    if paragraphs:
        text = _replace_paragraph(text, paragraphs[0])
    for target, replacement in phrases:
        if text.count(target) != 1:
            raise ValueError("Фраза «%s» должна встречаться ровно один раз" % target)
        text = text.replace(target, replacement, 1)
    if appends:
        parts = [text.strip()] if text.strip() else []
        parts.extend(appends)
        text = " ".join(parts)
    return text, " ".join(conclusions)


def _validate_incomplete(data: Any) -> dict:
    if not isinstance(data, dict) or set(data) != {"level", "reason"}:
        raise ValueError("Неполный осмотр должен содержать только level и reason")
    result = {}
    for key in ("level", "reason"):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Поле «%s» неполного осмотра обязательно" % key)
        result[key] = value
    return result


def incomplete_values(params: dict) -> dict:
    """Возвращает проверенные данные неполного осмотра или пустой словарь."""
    exam = _exam_map(params)
    if "__incomplete__" not in exam:
        return {}
    raw = exam["__incomplete__"]
    if not isinstance(raw, str):
        raise ValueError("Запись __incomplete__ должна быть строкой JSON")
    try:
        data = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Запись __incomplete__: некорректный JSON") from exc
    return _validate_incomplete(data)


def incomplete_text(values: dict) -> str:
    """Формирует фразу о неполном осмотре без выводов о слизистой и куполе."""
    data = _validate_incomplete(values)
    level = data["level"].strip().rstrip(".")
    reason = data["reason"].strip().rstrip(".")
    return f"Осмотр выполнен до {level}. Причина неполного осмотра — {reason}."


def normalize_access(variants: dict) -> dict:
    """Копирует варианты, заменяя только старый штатный текст доступа через ТСТ."""
    if not isinstance(variants, dict):
        raise ValueError("Варианты должны быть словарём")
    result = dict(variants)
    if result.get("Через ТСТ") == OLD_ACCESS:
        result["Через ТСТ"] = NEW_ACCESS
    return result

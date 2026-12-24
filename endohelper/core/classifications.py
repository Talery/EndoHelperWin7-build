"""Универсальные классификации профиля Compact (classifications.json)."""
import json
import os
from typing import Tuple

from endohelper.config.atomic_io import atomic_write_json
from endohelper.core.exam_parameters import (
    active_parameters,
    apply_parameters,
    render_parameter,
    validate_parameter,
)
from endohelper.core.finding_forms import SECTIONS

STATE_KEY = "__classifications__"


def _read_file(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as stream:
            data = json.load(stream)
    except FileNotFoundError:
        return {"version": 1, "profiles": {}}
    except json.JSONDecodeError as exc:
        raise ValueError("Файл classifications.json повреждён") from exc
    if (not isinstance(data, dict) or data.get("version") != 1
            or not isinstance(data.get("profiles"), dict)):
        raise ValueError("Неизвестный формат classifications.json")
    return data


def _validate_profile(profile: dict) -> None:
    if not isinstance(profile, dict):
        raise ValueError("Профиль классификаций повреждён")
    for section, items in profile.items():
        if section not in SECTIONS or not isinstance(items, dict):
            raise ValueError("Недопустимый отдел для классификации")
        names = set()
        for name, form in items.items():
            if (not isinstance(name, str) or not name or name != name.strip()
                    or name.startswith("__") or name.casefold() in names
                    or any(ch in name for ch in "[]{}\r\n")):
                raise ValueError("Проверьте названия классификаций: запрещены __*, повторы и скобки.")
            names.add(name.casefold())
            validate_classification(form)


def validate_classification(form: dict) -> None:
    """Проверяет определение классификации."""
    validate_parameter(form)


def load_classifications(texts_dir: str, profile_id: str) -> dict:
    """Читает определения классификаций профиля, не создавая файл."""
    data = _read_file(os.path.join(texts_dir, "classifications.json"))
    forms = data["profiles"].get(profile_id, {})
    _validate_profile(forms)
    return forms


def save_classifications(texts_dir: str, profile_id: str, forms: dict) -> None:
    """Проверяет и атомарно сохраняет классификации, сохраняя чужие профили."""
    _validate_profile(forms)
    path = os.path.join(texts_dir, "classifications.json")
    data = _read_file(path)
    _validate_profile(data["profiles"].get(profile_id, {}))
    data["profiles"][profile_id] = forms
    atomic_write_json(path, data)


def render_classification(form: dict, values: dict, *, preview: bool = False) -> Tuple[str, str]:
    """Возвращает описание и заключение выбранной классификации."""
    return render_parameter(form, values, preview=preview)


def active_classifications(forms: dict, params: dict):
    """Возвращает активные классификации раздела в порядке определения."""
    return active_parameters(forms, params, STATE_KEY)


def apply_classifications(text: str, forms: dict, params: dict) -> Tuple[str, str]:
    """Применяет активные классификации к описанию и заключению."""
    return apply_parameters(text, forms, params, STATE_KEY)

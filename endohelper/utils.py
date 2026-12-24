import datetime
import math
from typing import Any, Dict


# -------------------------------
# Даты
# -------------------------------

def format_date_dd_mm_yyyy(value: Any) -> str:
    # Привести дату к формату DD.MM.YYYY.
    """
    Приводит дату из Excel / pandas / datetime к формату DD.MM.YYYY
    Убирает время (00:00:00), NaT, nan и т.п.
    """
    if value is None:
        return ""

    # pandas / numpy NaT, nan
    try:
        if isinstance(value, float) and math.isnan(value):
            return ""
    except Exception:
        pass

    # datetime / date
    if isinstance(value, (datetime.datetime, datetime.date)):
        return value.strftime("%d.%m.%Y")

    # строка
    s = str(value).strip()
    if not s or s.lower() in ("nan", "nat", "<na>"):
        return ""

    # если строка вида "1995-08-31 00:00:00"
    try:
        dt = datetime.datetime.fromisoformat(s.replace("Z", ""))
        return dt.strftime("%d.%m.%Y")
    except Exception:
        pass

    return s


# -------------------------------
# Проверки пустых значений
# -------------------------------

def is_blank(value: Any) -> bool:
    # Проверить, что значение пустое / NaN / NaT.
    """
    Проверка, что значение пустое / NaN / NaT / ''
    """
    if value is None:
        return True

    try:
        if isinstance(value, float) and math.isnan(value):
            return True
    except Exception:
        pass

    s = str(value).strip()
    if not s:
        return True
    if s.lower() in ("nan", "nat", "<na>"):
        return True

    return False


# -------------------------------
# Замены (replacements)
# -------------------------------

def apply_replacement(value: Any, mapping: Dict[str, str]) -> str:
    # Применить точечную замену по словарю.
    """
    Если значение точно совпадает с ключом в mapping —
    заменяем, иначе возвращаем как строку.
    """
    if value is None:
        return ""

    s = str(value).strip()
    if not s:
        return ""

    return mapping.get(s, s)


# -------------------------------
# Имя выходного файла
# -------------------------------

def make_output_filename(data: Dict[str, Any]) -> str:
    # Сформировать безопасное имя файла без недопустимых символов.
    """
    Формирует имя файла БЕЗ подчёркиваний и БЕЗ даты.

    Формат:
        ФИО №<номер>.docx

    Пример:
        Петров Иван Георгиевич №21.docx
    """

    fio = str(data.get("ФИО", "")).strip()
    no = str(data.get("№", "")).strip()

    if not fio:
        fio = "Без ФИО"

    if no:
        name = f"{fio} №{no}"
    else:
        name = fio

    # Убираем недопустимые символы Windows
    forbidden = '<>:"/\\|?*'
    for ch in forbidden:
        name = name.replace(ch, "")

    return f"{name}.docx"

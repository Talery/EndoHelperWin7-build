# Названия колонок Excel (как в файле)
DATE = "Дата"
STUDY_NO = "№"
DEVICE_NO = "№_аппарата"
FIO = "ФИО"
BIRTH_DATE = "Дата_рождения"
ADDRESS = "Адрес"
DEPARTMENT = "Отделение"
DOCTOR = "Врач"
NURSE = "Медсестра"

REQUIRED_COLUMNS = [
    DATE,
    STUDY_NO,
    DEVICE_NO,
    FIO,
    BIRTH_DATE,
    DEPARTMENT,
    DOCTOR,
    NURSE,
]

# Ключи для пользовательского маппинга колонок.
COLUMN_KEYS = [
    "date",
    "study_no",
    "device_no",
    "fio",
    "birth_date",
    "address",
    "department",
    "doctor",
    "nurse",
]

# Значения колонок по умолчанию (соответствуют текущей структуре таблицы).
COLUMN_DEFAULTS = {
    "date": DATE,
    "study_no": STUDY_NO,
    "device_no": DEVICE_NO,
    "fio": FIO,
    "birth_date": BIRTH_DATE,
    "address": ADDRESS,
    "department": DEPARTMENT,
    "doctor": DOCTOR,
    "nurse": NURSE,
}

# Человекочитаемые названия для UI.
COLUMN_LABELS = {
    "date": "Дата",
    "study_no": "№ исследования",
    "device_no": "№ аппарата",
    "fio": "ФИО",
    "birth_date": "Дата рождения",
    "address": "Адрес",
    "department": "Отделение",
    "doctor": "Врач",
    "nurse": "Медсестра",
}

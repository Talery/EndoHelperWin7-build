import os
import re
from typing import Tuple


_PROTO_NUM_MARKERS = ("№", "No", "N")
_PROTO_NUM_RE = re.compile(
    r"^(?P<fio>.*?)\s+(?P<mark>"
    + "|".join(re.escape(mark) for mark in _PROTO_NUM_MARKERS)
    + r")\s*(?P<num>\S.*)$",
    re.IGNORECASE,
)


def split_name_and_protocol_num(name_no_ext: str) -> Tuple[str, str]:
    # Split "FIO №123" / "FIO No123" / "FIO N123" into ("FIO", "<mark>123").
    value = (name_no_ext or "").strip()
    if not value:
        return "", ""

    match = _PROTO_NUM_RE.match(value)
    if not match:
        return value, ""

    fio_part = (match.group("fio") or "").strip()
    mark = match.group("mark") or ""
    num_tail = (match.group("num") or "").strip()
    if not fio_part or not num_tail:
        return value, ""

    if mark.lower() == "no":
        mark = "No"
    elif mark.lower() == "n":
        mark = "N"
    else:
        mark = "№"

    return fio_part, f"{mark}{num_tail}"


def fio_to_initials(text: str) -> str:
    words = (text or "").strip().split()
    return " ".join([w[0].upper() for w in words if w])


def display_name_with_folder(save_path: str, shorten: bool) -> str:
    # Build compact display text for logs: "<fio> <protocol_no> (<folder>)".
    base = os.path.basename(save_path)
    name_no_ext = os.path.splitext(base)[0]
    folder = os.path.dirname(save_path)

    fio_part, num_part = split_name_and_protocol_num(name_no_ext)

    fio_show = fio_to_initials(fio_part) if shorten else fio_part
    main = f"{fio_show} {num_part}".strip()

    return f"{main} ({folder})" if folder else main

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List

TIME_HHMM_RE = re.compile(r"^\s*([01]?\d|2[0-3]):([0-5]\d)\s*$")
BASES_FILE_NAME = "operation_bases.json"


@dataclass(frozen=True)
class OperationBase:
    title: str = ""
    table_source_id: str = ""
    service_code: str = ""
    operation_name: str = ""
    main_disease: str = ""
    operation_description: str = ""
    operation_course: str = ""
    medical_devices: str = ""


@dataclass(frozen=True)
class OperationBasesPayload:
    default_base: str
    items: List[OperationBase]


from endohelper.core.services import operation_service_runtime as _runtime


normalize_operation_bases_payload = _runtime.normalize_operation_bases_payload
load_operation_bases = _runtime.load_operation_bases
save_operation_bases = _runtime.save_operation_bases
validate_time_hhmm = _runtime.validate_time_hhmm
build_operation_fields = _runtime.build_operation_fields
resolve_operation_default_filename = _runtime.resolve_operation_default_filename

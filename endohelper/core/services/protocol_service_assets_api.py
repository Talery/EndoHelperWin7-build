from dataclasses import dataclass
from typing import Dict, Tuple

from endohelper.core.protocol_modules import ModuleDef
from endohelper.core.services import protocol_service_runtime as _runtime

BASE_DEFAULTS_KEY = _runtime.BASE_DEFAULTS_KEY
SectionModules = Tuple[
    Dict[str, ModuleDef],
    Dict[str, ModuleDef],
    Dict[str, ModuleDef],
]


@dataclass(frozen=True)
class ProtocolAssets:
    esophagus_variants: Dict[str, str]
    stomach_variants: Dict[str, str]
    duodenum_variants: Dict[str, str]
    esophagus_modules: Dict[str, ModuleDef]
    stomach_modules: Dict[str, ModuleDef]
    duodenum_modules: Dict[str, ModuleDef]
    defaults_by_section: Dict[str, Dict[str, str]]

    def variants_tuple(self) -> Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]:
        return self.esophagus_variants, self.stomach_variants, self.duodenum_variants

    def modules_tuple(self) -> SectionModules:
        return self.esophagus_modules, self.stomach_modules, self.duodenum_modules


@dataclass(frozen=True)
class ModuleRowState:
    name: str
    label: str
    selected: bool
    needs_cm: bool
    cm_value: str
    param_keys: Tuple[str, ...] = ()
    param_values: Tuple[Tuple[str, str], ...] = ()
    is_insert: bool = False

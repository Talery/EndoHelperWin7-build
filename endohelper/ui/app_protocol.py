import tkinter as tk
from typing import Dict, Optional

from endohelper.core.protocol_modules import ModuleDef
from endohelper.ui.conclusion_dragdrop import ConclusionDragDropMixin
from endohelper.ui.protocol_assets import ProtocolAssetsMixin
from endohelper.ui.protocol_base import ProtocolBaseMixin
from endohelper.ui.protocol_modules_editor import ProtocolModulesEditorMixin
from endohelper.ui.protocol_runtime import ProtocolRuntimeMixin
from endohelper.ui.protocol_sections import ProtocolSectionsMixin


class AppProtocolMixin(
    ProtocolBaseMixin,
    ProtocolAssetsMixin,
    ProtocolRuntimeMixin,
    ProtocolSectionsMixin,
    ProtocolModulesEditorMixin,
    ConclusionDragDropMixin,
):
    cmb_esophagus = None
    cmb_stomach = None
    cmb_duodenum = None

    txt_esophagus: Optional[tk.Text] = None
    txt_stomach: Optional[tk.Text] = None
    txt_duodenum: Optional[tk.Text] = None
    txt_conclusion: Optional[tk.Text] = None
    txt_operation_course: Optional[tk.Text] = None
    txt_operation_medical_devices: Optional[tk.Text] = None

    frm_esophagus_modules = None
    frm_stomach_modules = None
    frm_duodenum_modules = None

    esophagus_variants: dict = {}
    stomach_variants: dict = {}
    duodenum_variants: dict = {}

    esophagus_modules: Dict[str, ModuleDef] = {}
    stomach_modules: Dict[str, ModuleDef] = {}
    duodenum_modules: Dict[str, ModuleDef] = {}

    defaults_by_section: Dict = {}
    conclusion_aliases_by_section: Dict = {}

    _section_text_cache: Dict = {}
    _conclusion_job = None
    _module_param_traces: Dict = {}

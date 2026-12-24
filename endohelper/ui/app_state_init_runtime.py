from endohelper.ui.app_state_init_vars import AppStateInitVarsMixin


class AppStateInitRuntimeMixin(AppStateInitVarsMixin):
    def _init_protocol_choice_state(self, module) -> None:
        self.esophagus_choice = module.tk.StringVar(value="")
        self.stomach_choice = module.tk.StringVar(value="")
        self.duodenum_choice = module.tk.StringVar(value="")

    def _init_protocol_variants_state(self) -> None:
        self.esophagus_variants = {}
        self.stomach_variants = {}
        self.duodenum_variants = {}

    def _init_module_definition_state(self) -> None:
        self.esophagus_modules = {}
        self.stomach_modules = {}
        self.duodenum_modules = {}
        self.exam_parameters = {}
        self.classifications = {}
        self.conclusion_aliases_by_section = {}

    def _init_widget_placeholders(self) -> None:
        self.cmb_esophagus = None
        self.cmb_stomach = None
        self.cmb_duodenum = None

        self.txt_esophagus = None
        self.txt_stomach = None
        self.txt_duodenum = None
        self.txt_conclusion = None
        self.txt_operation_course = None
        self.txt_operation_medical_devices = None

        self.frm_esophagus_modules = None
        self.frm_stomach_modules = None
        self.frm_duodenum_modules = None

    def _init_selected_module_state(self) -> None:
        self.selected_modules = {
            "esophagus": [],
            "stomach": [],
            "duodenum": [],
        }
        self.insert_modules_applied = {
            "esophagus": [],
            "stomach": [],
            "duodenum": [],
        }

    def _init_module_param_state(self) -> None:
        self.module_params = {
            "esophagus": {},
            "stomach": {},
            "duodenum": {},
        }
        self.module_param_vars = {
            "esophagus": {},
            "stomach": {},
            "duodenum": {},
        }
        self.module_param_entries = {
            "esophagus": {},
            "stomach": {},
            "duodenum": {},
        }
        self._module_param_traces = {}
        self.modules_vars = {
            "esophagus": {},
            "stomach": {},
            "duodenum": {},
        }

    def _init_runtime_cache_state(self) -> None:
        self._section_text_cache = {}
        self._manual_section_overrides = {
            "esophagus": False,
            "stomach": False,
            "duodenum": False,
        }
        self._manual_section_auto_findings = {
            "esophagus": [],
            "stomach": [],
            "duodenum": [],
        }
        self._manual_section_auto_suffix = {
            "esophagus": "",
            "stomach": "",
            "duodenum": "",
        }
        self._manual_conclusion_auto_findings = []
        self._manual_conclusion_auto_suffix = ""
        self._manual_conclusion_override = False
        self._conclusion_job = None
        self._replacements_cache_value = None
        self._replacements_cache_fingerprint = None
        self.last_saved_path = ""
        self.last_saved_file = None

    def init_state(self):
        module = self._app_state_module()
        active_profile = module.load_active_profile(self._profile_state_path())
        self.active_profile_id = module.normalize_profile_id(active_profile)
        self.profile_var = module.tk.StringVar(value=self.active_profile_id)
        self._profile_buttons = {}

        settings = self._load_profile_settings(self.active_profile_id)

        self._init_path_state(module, settings)
        self._init_operation_state(module, settings)
        self._init_flags_state(module, settings)
        self._init_sheet_state(module, settings)
        self._init_protocol_choice_state(module)
        self._init_protocol_variants_state()
        self._init_module_definition_state()
        self._init_widget_placeholders()
        self._init_selected_module_state()
        self._init_module_param_state()
        self._init_runtime_cache_state()

        self._apply_window_geometry(settings.get("window_geometry", ""))
        self._apply_profile_window_title()

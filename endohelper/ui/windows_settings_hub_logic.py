from endohelper.ui.windows_settings_hub_actions import SettingsHubActionsMixin
from endohelper.ui.windows_settings_hub_paths import SettingsHubPathsMixin
from endohelper.ui.windows_settings_hub_search import SettingsHubSearchMixin
from endohelper.ui.windows_settings_hub_state import SettingsHubStateMixin
from endohelper.ui.windows_settings_hub_validation import SettingsHubValidationMixin


class SettingsHubLogicMixin(
    SettingsHubActionsMixin,
    SettingsHubStateMixin,
    SettingsHubValidationMixin,
    SettingsHubSearchMixin,
    SettingsHubPathsMixin,
):
    pass
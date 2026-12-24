from endohelper.ui.app_ui_profiles_panel import AppUIProfilesPanelMixin
from endohelper.ui.app_ui_profiles_refresh import AppUIProfilesRefreshMixin
from endohelper.ui.app_ui_profiles_sections import AppUIProfilesSectionsMixin


class AppUIProfilesMixin(
    AppUIProfilesPanelMixin,
    AppUIProfilesRefreshMixin,
    AppUIProfilesSectionsMixin,
):
    pass

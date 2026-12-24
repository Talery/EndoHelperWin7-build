from endohelper.core.services.generation_service import (
    format_study_lookup_caption,
    list_study_numbers,
    lookup_study_row,
)
from endohelper.ui.app_actions_lookup_cache import AppActionsLookupCacheMixin
from endohelper.ui.app_actions_lookup_caption import AppActionsLookupCaptionMixin
from endohelper.ui.app_actions_lookup_refresh import AppActionsLookupRefreshMixin
from endohelper.ui.app_actions_lookup_scheduler import AppActionsLookupSchedulerMixin
from endohelper.ui.app_actions_lookup_suggestions import AppActionsLookupSuggestionsMixin


class AppActionsLookupMixin(
    AppActionsLookupRefreshMixin,
    AppActionsLookupSuggestionsMixin,
    AppActionsLookupCaptionMixin,
    AppActionsLookupSchedulerMixin,
    AppActionsLookupCacheMixin,
):
    pass

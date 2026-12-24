from endohelper.ui.app_state import AppStateMixin


class StateManager(AppStateMixin):
    def __init__(self, app):
        object.__setattr__(self, "_app", app)

    def __getattr__(self, name):
        return getattr(object.__getattribute__(self, "_app"), name)

    def __setattr__(self, name, value):
        if name == "_app":
            object.__setattr__(self, name, value)
            return
        setattr(object.__getattribute__(self, "_app"), name, value)

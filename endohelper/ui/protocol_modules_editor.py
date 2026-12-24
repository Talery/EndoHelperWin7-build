from endohelper.ui.protocol_modules_editor_helpers import ProtocolModulesEditorHelpersMixin
from endohelper.ui.protocol_modules_editor_insert import ProtocolModulesEditorInsertMixin
from endohelper.ui.protocol_modules_editor_render import ProtocolModulesEditorRenderMixin


class ProtocolModulesEditorMixin(
    ProtocolModulesEditorRenderMixin,
    ProtocolModulesEditorInsertMixin,
    ProtocolModulesEditorHelpersMixin,
):
    REGULAR_MODULES_PER_COLUMN = 4

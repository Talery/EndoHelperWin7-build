from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from endohelper.ui.background_worker import UiBackgroundWorker
from endohelper.ui.protocol_controller import ProtocolController

if TYPE_CHECKING:
    from endohelper.engines.word_preview_process import WordPreviewProcess


@dataclass
class AppServices:
    background_worker: Optional[UiBackgroundWorker] = None
    protocol_controller: Optional[ProtocolController] = None
    study_lookup_worker: Optional[UiBackgroundWorker] = None
    update_worker: Optional[UiBackgroundWorker] = None
    word_preview_process: Optional["WordPreviewProcess"] = None

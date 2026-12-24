from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Set, Tuple, Union

from endohelper.engines.word_com_error_types import WORD_COM_OPERATION_ERRORS


def _safe_word_get(target, attr: str, default=None):
    try:
        return getattr(target, attr)
    except WORD_COM_OPERATION_ERRORS:
        return default


def _safe_word_set(target, attr: str, value) -> bool:
    try:
        setattr(target, attr, value)
        return True
    except WORD_COM_OPERATION_ERRORS:
        return False

def _snapshot_open_docs(app) -> Set[str]:
    keys: Set[str] = set()
    for i in range(1, int(app.Documents.Count) + 1):
        document = app.Documents(i)
        keys.add(str(document.FullName or document.Name))
    return keys


def _close_document_quietly(doc) -> None:
    try:
        if doc is not None:
            doc.Close(SaveChanges=False)
    except WORD_COM_OPERATION_ERRORS:
        pass


def _prepare_word_for_print_dialog(word, file_path_for_word: str):
    old_visible = _safe_word_get(word, "Visible")
    old_alerts = _safe_word_get(word, "DisplayAlerts")

    docs_before = _snapshot_open_docs(word)

    _safe_word_set(word, "Visible", True)
    if old_alerts is not None:
        _safe_word_set(word, "DisplayAlerts", old_alerts)

    doc = word.Documents.Open(file_path_for_word, ReadOnly=True, AddToRecentFiles=False)
    try:
        doc.Activate()
    except WORD_COM_OPERATION_ERRORS:
        pass
    try:
        word.Activate()
    except WORD_COM_OPERATION_ERRORS:
        pass

    return doc, old_visible, old_alerts, docs_before


def _show_print_dialog_with_fallback(word) -> None:
    dialog_error = None

    try:
        # 88 = wdDialogFilePrint
        word.Dialogs(88).Show()
        return
    except WORD_COM_OPERATION_ERRORS as exc:
        dialog_error = exc

    # Fallback for older Word versions (including Word 2010).
    try:
        word.WordBasic.FilePrint()
        return
    except WORD_COM_OPERATION_ERRORS:
        pass

    if dialog_error is not None:
        raise dialog_error


def _cleanup_after_print_dialog(
    word,
    doc,
    docs_before: Set[str],
    old_alerts: object,
    old_visible: object,
) -> None:
    if doc is not None and _safe_word_get(doc, "FullName") not in docs_before:
        _close_document_quietly(doc)

    if word is not None and old_alerts is not None:
        _safe_word_set(word, "DisplayAlerts", old_alerts)

    if word is not None and old_visible is not None:
        _safe_word_set(word, "Visible", old_visible)
    elif word is not None:
        # Keep Word hidden if we do not know previous visibility.
        _safe_word_set(word, "Visible", False)


@dataclass
class _PrintDialogContext:
    word: object = None
    doc: object = None
    old_visible: object = None
    old_alerts: object = None
    docs_before: Set[str] = field(default_factory=set)


@dataclass(frozen=True)
class _WordUiState:
    visible: object = None
    display_alerts: object = None
    screen_updating: object = None

    def as_tuple(self) -> Tuple[object, object, object]:
        return (self.visible, self.display_alerts, self.screen_updating)


def _capture_word_ui_state(word) -> _WordUiState:
    return _WordUiState(
        visible=_safe_word_get(word, "Visible"),
        display_alerts=_safe_word_get(word, "DisplayAlerts"),
        screen_updating=_safe_word_get(word, "ScreenUpdating"),
    )


def _apply_word_ui_state(word, state: _WordUiState) -> None:
    if state.visible is not None:
        _safe_word_set(word, "Visible", state.visible)
    if state.display_alerts is not None:
        _safe_word_set(word, "DisplayAlerts", state.display_alerts)
    if state.screen_updating is not None:
        _safe_word_set(word, "ScreenUpdating", state.screen_updating)


def _apply_quiet_word_ui_state(word) -> None:
    _apply_word_ui_state(
        word,
        _WordUiState(visible=False, display_alerts=0, screen_updating=False),
    )


def _restore_word_ui_state(
    word,
    old_visible: Union[_WordUiState, object],
    old_alerts: Optional[object] = None,
    old_screen: Optional[object] = None,
) -> None:
    if isinstance(old_visible, _WordUiState):
        state = old_visible
    else:
        state = _WordUiState(
            visible=old_visible,
            display_alerts=old_alerts,
            screen_updating=old_screen,
        )
    _apply_word_ui_state(word, state)


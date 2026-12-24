from __future__ import annotations

import ctypes
import os
import time
import zipfile
from io import BytesIO
from typing import Callable, Dict, Union

from endohelper.engines.word_com_error_types import WORD_COM_OPERATION_ERRORS
from endohelper.engines.placeholders import apply_placeholders, normalize_fields
from endohelper.engines.template_base import TemplateEngine


def _load_in_writer(manager, data: bytes, print_dialog: bool) -> bool:
    """Передать документ Writer через UNO и печатать только из его собственного окна."""
    stream = manager.createInstance("com.sun.star.io.Pipe")
    stream.writeBytes(data)
    stream.closeOutput()

    def prop(name, value):
        item = manager.Bridge_GetStruct("com.sun.star.beans.PropertyValue")
        item.Name = name
        item.Value = value
        return item

    desktop = manager.createInstance("com.sun.star.frame.Desktop")
    options = (prop("InputStream", stream), prop("FilterName", "writer8"),
               prop("AsTemplate", True), prop("PickListEntry", False),
               prop("MacroExecutionMode", 0), prop("UpdateDocMode", 0))
    doc = desktop.loadComponentFromURL("private:stream", "_blank", 0, options)
    if doc is None:
        raise RuntimeError("Writer не открыл документ.")
    if print_dialog:
        try:
            frame = doc.getCurrentController().getFrame()
            dispatcher = manager.createInstance("com.sun.star.frame.DispatchHelper")
            dispatcher.executeDispatch(frame, ".uno:Print", "", 0, ())
        except WORD_COM_OPERATION_ERRORS:
            # Документ уже открыт, пользователь может вызвать печать в самом Writer.
            return False
    return True


def _open_in_writer(data: bytes, *, print_dialog: bool) -> bool:
    try:
        import pythoncom
        from win32com.client import Dispatch

        pythoncom.CoInitialize()
        try:
            return _load_in_writer(Dispatch("com.sun.star.ServiceManager"), data, print_dialog)
        finally:
            pythoncom.CoUninitialize()
    except (ImportError,) + WORD_COM_OPERATION_ERRORS as exc:
        raise RuntimeError(
            "Не удалось открыть ODT без временного файла. Проверьте установку LibreOffice Writer "
            "или сохраните документ через «Сформировать»."
        ) from exc


def _rewrite_odt_with_replaced_content(template_path: str, out_path: Union[str, BytesIO], fields: Dict[str, str]) -> None:
    """Rewrite `content.xml` inside ODT zip and save to `out_path`."""
    fields = normalize_fields(fields)

    if not zipfile.is_zipfile(template_path):
        raise ValueError("ODT file must be a zip archive (possibly corrupted .odt)")

    if isinstance(out_path, str):
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)

    with zipfile.ZipFile(template_path, "r") as zin:
        try:
            names = zin.namelist()
        except Exception as exc:
            raise ValueError(f"Cannot read ODT structure: {exc}") from exc

        if "content.xml" not in names:
            raise ValueError("ODT does not contain content.xml")

        content_xml = zin.read("content.xml").decode("utf-8", errors="replace")
        new_content = apply_placeholders(content_xml, fields)

        with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                name = info.filename
                if name == "content.xml":
                    zout.writestr(name, new_content.encode("utf-8"))
                else:
                    zout.writestr(info, zin.read(name))


def _get_foreground_window_title() -> str:
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return ""
        length = int(user32.GetWindowTextLengthW(hwnd))
        if length <= 0:
            return ""
        buffer = ctypes.create_unicode_buffer(length + 1)
        copied = int(user32.GetWindowTextW(hwnd, buffer, length + 1))
        if copied <= 0:
            return ""
        return buffer.value or ""
    except Exception:
        return ""


def _is_target_window_title(title: str, file_path: str, *, require_document_title: bool = False) -> bool:
    lowered = (title or "").strip().lower()
    if not lowered:
        return False

    file_name = os.path.basename(file_path).lower()
    file_stem = os.path.splitext(file_name)[0]

    if file_name and file_name in lowered:
        return True
    if file_stem and file_stem in lowered:
        return True
    return not require_document_title and ("libreoffice" in lowered or "openoffice" in lowered)


def _send_ctrl_p_shortcut() -> bool:
    try:
        user32 = ctypes.windll.user32
    except Exception:
        return False

    vk_control = 0x11
    vk_p = 0x50
    keyup = 0x0002

    try:
        user32.keybd_event(vk_control, 0, 0, 0)
        user32.keybd_event(vk_p, 0, 0, 0)
        user32.keybd_event(vk_p, 0, keyup, 0)
        user32.keybd_event(vk_control, 0, keyup, 0)
        return True
    except Exception:
        return False


def _open_file_and_try_print_shortcut(
    file_path: str,
    startfile: Callable[..., None],
    timeout_s: float = 4.0,
    poll_s: float = 0.2,
    *,
    require_document_title: bool = False,
) -> bool:
    # Open ODT first, then try Ctrl+P on the foreground ODT app window.
    startfile(file_path)  # type: ignore[misc]

    deadline = time.monotonic() + max(timeout_s, 0.0)
    sleep_interval = max(poll_s, 0.05)
    while time.monotonic() < deadline:
        if _is_target_window_title(
            _get_foreground_window_title(), file_path, require_document_title=require_document_title
        ):
            return _send_ctrl_p_shortcut()
        time.sleep(sleep_interval)
    return False


class OdtPlaceholderEngine(TemplateEngine):
    """ODT template engine based on placeholder replacement in content.xml."""

    def fill(self, template_path: str, out_path: str, fields: Dict[str, str]) -> None:
        template_path = os.path.abspath(template_path)
        out_path = os.path.abspath(out_path)

        if not os.path.exists(template_path):
            raise FileNotFoundError(f"Template not found: {template_path}")

        _rewrite_odt_with_replaced_content(template_path, out_path, fields)

    def _open_template(self, template_path: str, fields: Dict[str, str], *, print_dialog: bool) -> bool:
        if not os.path.isfile(template_path):
            raise FileNotFoundError(f"Template not found: {template_path}")
        with BytesIO() as data:
            _rewrite_odt_with_replaced_content(template_path, data, fields)
            return _open_in_writer(data.getvalue(), print_dialog=print_dialog)

    def preview(self, template_path: str, fields: Dict[str, str]) -> None:
        self._open_template(template_path, fields, print_dialog=False)

    def print_template_dialog(self, template_path: str, fields: Dict[str, str]) -> bool:
        return self._open_template(template_path, fields, print_dialog=True)

    def print_dialog(self, file_path: str) -> None:
        """
        For ODT on Windows we open the document and try to trigger Ctrl+P.
        If `open` is unavailable, fall back to shell `print` verb.
        """
        file_path = os.path.abspath(file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Print file not found: {file_path}")

        startfile = getattr(os, "startfile", None)
        if startfile is None:
            raise RuntimeError("ODT print is supported only on Windows.")

        opened_for_manual_print = False
        try:
            shortcut_sent = _open_file_and_try_print_shortcut(file_path, startfile)
            opened_for_manual_print = True
            if shortcut_sent:
                return
        except Exception:
            pass

        if opened_for_manual_print:
            return

        try:
            startfile(file_path, "print")  # type: ignore[misc]
        except Exception as print_error:
            try:
                startfile(file_path)  # type: ignore[misc]
            except Exception:
                raise print_error

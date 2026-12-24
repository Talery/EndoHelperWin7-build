from __future__ import annotations

import tkinter as tk

from endohelper.ui.protocol_controller import ProtocolController


class ProtocolBaseMixin:
    _protocol_controller = None

    def _set_protocol_controller(self, controller: ProtocolController) -> ProtocolController:
        if isinstance(controller, ProtocolController):
            self._protocol_controller = controller
            services = getattr(self, "services", None)
            if services is not None and hasattr(services, "protocol_controller"):
                try:
                    services.protocol_controller = controller
                except Exception:
                    pass
            try:
                self.protocol_controller = controller
            except Exception:
                pass
        return self._protocol_controller

    def _get_protocol_controller(self) -> ProtocolController:
        services = getattr(self, "services", None)
        if services is not None:
            from_services = getattr(services, "protocol_controller", None)
            if isinstance(from_services, ProtocolController):
                self._protocol_controller = from_services
                return from_services
        local = getattr(self, "_protocol_controller", None)
        if isinstance(local, ProtocolController):
            return local
        controller = getattr(self, "protocol_controller", None)
        if isinstance(controller, ProtocolController):
            self._protocol_controller = controller
            return controller
        local = ProtocolController(self)
        return self._set_protocol_controller(local)

    def _controller_log(self, action: str, section: str = "") -> None:
        try:
            self._get_protocol_controller().log_action(action=action, section=section)
        except Exception:
            pass

    def _set_text(self, txt: tk.Text, value: str):
        if hasattr(txt, "set_section_value"):
            txt.set_section_value(value or "")
            return
        txt.delete("1.0", "end")
        txt.insert("1.0", value or "")
        if txt is getattr(self, "txt_conclusion", None):
            self._clear_conclusion_drag_visuals()
            self._refresh_conclusion_drag_hint()

    def _get_text(self, txt: tk.Text) -> str:
        return (txt.get("1.0", "end") or "").rstrip()

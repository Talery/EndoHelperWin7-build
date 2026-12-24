class AppStateProfileMetaGeometryMixin:
    @staticmethod
    def _app_state_module():
        from endohelper.ui import app_state as app_state_module

        return app_state_module

    def _normalize_window_geometry(self, value: str) -> str:
        module = self._app_state_module()
        raw = str(value or "").strip()
        if not raw:
            return ""

        match = module.re.match(r"^\s*(\d+)x(\d+)([+-]\d+)([+-]\d+)\s*$", raw)
        if not match:
            return ""

        try:
            width = int(match.group(1))
            height = int(match.group(2))
            pos_x = int(match.group(3))
            pos_y = int(match.group(4))
        except Exception:
            return ""

        try:
            screen_w = int(self.winfo_screenwidth())
            screen_h = int(self.winfo_screenheight())
        except Exception:
            screen_w = 1080
            screen_h = 720

        screen_w = int(screen_w or 0)
        screen_h = int(screen_h or 0)
        if screen_w <= 0:
            screen_w = 1080
        if screen_h <= 0:
            screen_h = 720

        min_w = min(860, screen_w)
        min_h = min(560, screen_h)
        width = max(min_w, min(width, screen_w))
        height = max(min_h, min(height, screen_h))

        max_x = max(0, screen_w - width)
        max_y = max(0, screen_h - height)
        pos_x = max(0, min(pos_x, max_x))
        pos_y = max(0, min(pos_y, max_y))

        return f"{width}x{height}+{pos_x}+{pos_y}"

    def _apply_window_geometry(self, value: str) -> None:
        geometry = self._normalize_window_geometry(value)
        if not geometry:
            return
        try:
            self.geometry(geometry)
        except Exception:
            pass

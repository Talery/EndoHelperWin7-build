import tkinter as tk


class CircleSpinner(tk.Label):
    _FRAMES = ("\u25d0", "\u25d3", "\u25d1", "\u25d2")

    def __init__(self, master):
        super().__init__(
            master,
            text="\u25cb",
            width=2,
            font=("Segoe UI", 11),
            fg="#666666",
        )
        self._job = None
        self._running = False
        self._frame_idx = 0
        self._interval_ms = 90
        self.bind("<Destroy>", lambda _e: self.stop(), add="+")

    def start(self, interval: int = 90):
        try:
            self._interval_ms = max(60, int(interval or 90))
        except Exception:
            self._interval_ms = 90
        if self._running:
            return
        self._running = True
        try:
            self.configure(fg="#1F5D2F")
        except Exception:
            pass
        self._tick()

    def stop(self):
        self._running = False
        job = self._job
        self._job = None
        if job is not None:
            try:
                self.after_cancel(job)
            except Exception:
                pass
        try:
            self.configure(text="\u25cb", fg="#666666")
        except Exception:
            pass

    def _tick(self):
        if not self._running:
            return
        frame = self._FRAMES[self._frame_idx % len(self._FRAMES)]
        self._frame_idx += 1
        try:
            self.configure(text=frame)
        except Exception:
            return
        try:
            self._job = self.after(self._interval_ms, self._tick)
        except Exception:
            self._job = None

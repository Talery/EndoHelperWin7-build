from typing import Optional


class AppActionsLookupSchedulerMixin:
    def _cancel_pending_study_lookup(self):
        self._study_lookup_token = None
        self._study_lookup_pending = None
        self._study_lookup_last_key = None
        self._study_lookup_last_fio = ""
        self._study_lookup_birth = ""
        job = getattr(self, "_study_lookup_job", None)
        if not job:
            return
        try:
            self.after_cancel(job)
        except Exception:
            pass
        self._study_lookup_job = None

    def queue_study_lookup(self, delay_ms: Optional[int] = None):
        delay = self._study_lookup_delay_ms if delay_ms is None else int(delay_ms)
        self._cancel_pending_study_lookup()
        if delay <= 0:
            self.refresh_study_lookup()
            return

        study_no = getattr(self, "study_no_var", None)
        if study_no is not None:
            searching = bool(str(study_no.get() or "").strip())
            self._set_study_lookup_caption("Пациент: поиск…" if searching else "Пациент: —")

        def _run():
            self._study_lookup_job = None
            self.refresh_study_lookup()

        try:
            self._study_lookup_job = self.after(delay, _run)
        except Exception:
            self.refresh_study_lookup()

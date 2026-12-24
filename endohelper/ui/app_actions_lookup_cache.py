import os


class AppActionsLookupCacheMixin:
    @staticmethod
    def _dict_request_key(data):
        if not isinstance(data, dict):
            return ()
        normalized = []
        for raw_key, raw_value in data.items():
            key = str(raw_key or "").strip()
            value = str(raw_value or "").strip()
            if not key or not value:
                continue
            normalized.append((key, value))
        return tuple(sorted(normalized))

    def _build_study_lookup_request_key(
        self,
        excel_path: str,
        study_no: str,
        sheet_name: str,
        use_active_sheet: bool,
        column_map,
        column_cells,
    ):
        return (
            excel_path,
            study_no,
            sheet_name,
            bool(use_active_sheet),
            self._dict_request_key(column_map),
            self._dict_request_key(column_cells),
        )

    def _build_study_no_suggestions_cache_key(
        self,
        excel_path: str,
        sheet_name: str,
        use_active_sheet: bool,
        column_map,
    ):
        path = self._normalize((excel_path or "").strip())
        if not path or not os.path.exists(path):
            return None
        try:
            stat = os.stat(path)
            mtime_ns = getattr(stat, "st_mtime_ns", int(stat.st_mtime * 1_000_000_000))
            fingerprint = (path, mtime_ns, stat.st_size)
        except Exception:
            fingerprint = (path, None, None)
        return (
            fingerprint,
            str(sheet_name or "").strip(),
            bool(use_active_sheet),
            self._dict_request_key(column_map),
        )

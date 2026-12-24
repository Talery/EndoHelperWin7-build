class AppActionsLookupSuggestionsMixin:
    def _load_study_no_suggestions_all(self):
        context_getter = getattr(self, "_resolve_study_table_context", None)
        try:
            table_ctx = context_getter() if callable(context_getter) else {}
        except Exception:
            self._study_no_suggestions_cache_key = None
            self._study_no_suggestions_all = ()
            return ()

        excel_path = self._normalize(str((table_ctx or {}).get("excel_path", "") or "").strip())
        sheet_name = str((table_ctx or {}).get("sheet_name", "") or "").strip()
        use_active_sheet = bool((table_ctx or {}).get("use_active_sheet", False))
        column_map = (table_ctx or {}).get("column_mapping", None)

        key = self._build_study_no_suggestions_cache_key(excel_path, sheet_name, use_active_sheet, column_map)
        if key is None:
            self._study_no_suggestions_cache_key = None
            self._study_no_suggestions_all = ()
            return ()

        cached_key = getattr(self, "_study_no_suggestions_cache_key", None)
        cached_values = getattr(self, "_study_no_suggestions_all", ())
        if cached_key == key and isinstance(cached_values, tuple):
            return cached_values

        from endohelper.ui import app_actions_lookup as lookup_module

        values = lookup_module.list_study_numbers(
            excel_path,
            sheet_name=sheet_name or None,
            use_active_sheet=use_active_sheet,
            column_map=column_map if isinstance(column_map, dict) else None,
            limit=5000,
        )
        normalized = []
        seen = set()
        for value in values:
            item = str(value or "").strip()
            if not item or item in seen:
                continue
            seen.add(item)
            normalized.append(item)
        self._study_no_suggestions_cache_key = key
        self._study_no_suggestions_all = tuple(normalized)
        return self._study_no_suggestions_all

    def refresh_study_no_suggestions(self, limit: int = 12):
        widget = getattr(self, "ent_no", None)
        if widget is None:
            return
        current_prefix = str(self.study_no_var.get() or "").strip()
        values = []
        if current_prefix:
            all_values = self._load_study_no_suggestions_all()
            values = [value for value in all_values if str(value).startswith(current_prefix)]
            values = values[: max(1, int(limit))]
        try:
            widget.configure(values=values)
        except Exception:
            pass

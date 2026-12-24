class ImportPreviewViewMixin:
    def _update_summary(self) -> None:
        all_rows = len(getattr(self.preview, "diff_rows", ()) or ())
        filtered_rows = len(self._iter_rows())
        selected = ", ".join(self.selected_scopes()) or "ничего"
        text = (
            f"Режим: {getattr(self.preview, 'mode', '')}; "
            f"профилей: {len(getattr(self.preview, 'profile_previews', ()) or ())}; "
            f"строк diff: {filtered_rows}/{all_rows}; "
            f"выбрано: {selected}"
        )
        self._summary_var.set(text)

    def _fill_rows(self):
        self.tree.delete(*self.tree.get_children())
        rows = self._iter_rows()
        for row in rows:
            action = self._ACTION_LABELS.get(self._safe(getattr(row, "action", "")).lower(), self._safe(getattr(row, "action", "")))
            scope_raw = self._safe(getattr(row, "scope", "")).lower()
            scope = self._SCOPE_LABELS.get(scope_raw, self._safe(getattr(row, "scope", "")))
            self.tree.insert(
                "",
                "end",
                values=(
                    self._safe(getattr(row, "profile_id", "")),
                    scope,
                    self._safe(getattr(row, "key", "")),
                    action,
                    self._safe(getattr(row, "current_value", "")),
                    self._safe(getattr(row, "incoming_value", "")),
                ),
            )

        if not rows:
            self.tree.insert("", "end", values=("", "", "(изменений не обнаружено)", "", "", ""))

        self._update_summary()
        has_scopes = bool(self.selected_scopes())
        try:
            self._apply_btn.configure(state=("normal" if has_scopes else "disabled"))
        except Exception:
            pass

    def _on_scope_changed(self):
        self._fill_rows()

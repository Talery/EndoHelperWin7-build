from typing import List, Tuple

from endohelper.core.services.bundle_import import (
    IMPORT_SCOPE_DOC_ASSETS,
    IMPORT_SCOPES_DEFAULT,
    ImportDiffRow,
)


class ImportPreviewRowsMixin:
    @staticmethod
    def _safe(value: object) -> str:
        return str(value or "")

    def selected_scopes(self) -> Tuple[str, ...]:
        scopes = []
        for scope in IMPORT_SCOPES_DEFAULT:
            var = self._scope_vars.get(scope)
            if var is None:
                continue
            try:
                if bool(var.get()):
                    scopes.append(scope)
            except Exception:
                continue
        return tuple(scopes)

    def _iter_rows(self) -> List[ImportDiffRow]:
        selected = set(self.selected_scopes())
        rows = [
            row
            for row in list(getattr(self.preview, "diff_rows", ()) or ())
            if self._safe(getattr(row, "scope", "")).lower() in selected
        ]

        if IMPORT_SCOPE_DOC_ASSETS in selected:
            doc_count = int(getattr(self.preview, "doc_files_count", 0) or 0)
            if doc_count > 0:
                rows.append(
                    ImportDiffRow(
                        profile_id="*",
                        scope=IMPORT_SCOPE_DOC_ASSETS,
                        key="assets/doc",
                        action="update",
                        current_value="",
                        incoming_value=f"\u0444\u0430\u0439\u043b\u043e\u0432: {doc_count}",
                    )
                )

        rows.sort(
            key=lambda row: (
                self._safe(getattr(row, "profile_id", "")).lower(),
                self._safe(getattr(row, "scope", "")).lower(),
                self._safe(getattr(row, "key", "")).lower(),
                self._safe(getattr(row, "action", "")).lower(),
            )
        )
        return rows

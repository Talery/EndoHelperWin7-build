class AppActionsLookupCaptionMixin:
    def _set_study_lookup_caption(self, text: str, style: str = "Muted.TLabel"):
        caption = (text or "").strip() or "\u041f\u0430\u0446\u0438\u0435\u043d\u0442: \u2014"
        caption_var = getattr(self, "study_lookup_caption_var", None)
        try:
            if caption_var is not None and hasattr(caption_var, "set"):
                caption_var.set(caption)
        except Exception:
            pass

        label = getattr(self, "study_lookup_label", None)
        if label is not None:
            try:
                label.configure(style=style)
            except Exception:
                pass
            if not (caption_var is not None and hasattr(caption_var, "set")):
                try:
                    label.configure(text=caption)
                except Exception:
                    pass

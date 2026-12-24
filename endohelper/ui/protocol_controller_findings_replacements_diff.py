from __future__ import annotations

import difflib
import os
from typing import Dict, List

from endohelper.ui.protocol_controller_findings_chunks import (
    ProtocolControllerFindingsChunksMixin,
)


class ProtocolControllerFindingsReplacementsDiffMixin(ProtocolControllerFindingsChunksMixin):
    @staticmethod
    def _common_suffix(left: str, right: str) -> str:
        a = str(left or "")
        b = str(right or "")
        if not a or not b:
            return ""
        i = 0
        limit = min(len(a), len(b))
        while i < limit and a[-(i + 1)] == b[-(i + 1)]:
            i += 1
        if i <= 0:
            return ""
        return a[-i:]

    @classmethod
    def _diff_replacement_pairs(cls, base_text: str, full_text: str) -> List[Dict[str, str]]:
        base_chunks = cls._split_chunks(base_text)
        full_chunks = cls._split_chunks(full_text)
        if not base_chunks or not full_chunks:
            return []
        matcher = difflib.SequenceMatcher(a=base_chunks, b=full_chunks, autojunk=False)
        out: List[Dict[str, str]] = []
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                continue
            old_parts = base_chunks[i1:i2]
            new_parts = full_chunks[j1:j2]
            pair_count = max(len(old_parts), len(new_parts))
            for idx in range(pair_count):
                old_sentence = old_parts[idx] if idx < len(old_parts) else ""
                new_sentence = new_parts[idx] if idx < len(new_parts) else ""
                if str(old_sentence or "").strip() == str(new_sentence or "").strip():
                    continue
                prefix = os.path.commonprefix([str(old_sentence or ""), str(new_sentence or "")])
                old_tail = str(old_sentence or "")[len(prefix) :]
                new_tail = str(new_sentence or "")[len(prefix) :]
                suffix = cls._common_suffix(old_tail, new_tail)
                old_core = old_tail[: len(old_tail) - len(suffix)] if suffix else old_tail
                new_core = new_tail[: len(new_tail) - len(suffix)] if suffix else new_tail
                if str(old_core or "").strip() == str(new_core or "").strip():
                    continue
                out.append(
                    {
                        "old": old_core,
                        "new": new_core,
                        "prefix": prefix,
                        "suffix": suffix,
                    }
                )
        return out

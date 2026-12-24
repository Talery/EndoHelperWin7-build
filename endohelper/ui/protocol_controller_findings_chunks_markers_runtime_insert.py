from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from endohelper.ui.protocol_controller_findings_chunks_markers_codec import (
    ProtocolControllerFindingsChunkMarkersCodecMixin,
)


class ProtocolControllerFindingsChunkMarkersRuntimeInsertMixin(ProtocolControllerFindingsChunkMarkersCodecMixin):
    @classmethod
    def _insert_chunk_with_anchors(
        cls,
        current_text: str,
        chunk: str,
        left_anchor: str,
        right_anchor: str,
    ) -> Tuple[str, Dict[str, str], bool]:
        current = str(current_text or "")
        sentence = cls._ensure_sentence_tail(chunk)
        if not sentence:
            return current, {}, False
        if cls._contains_chunk(current, sentence):
            return current, {}, False

        left_span = cls._find_chunk_span(current, left_anchor) if left_anchor else None
        right_span = cls._find_chunk_span(current, right_anchor) if right_anchor else None
        insert_at = len(current)
        if left_span and right_span and left_span[1] <= right_span[0]:
            insert_at = right_span[0]
        elif left_span:
            insert_at = left_span[1]
        elif right_span:
            insert_at = right_span[0]

        before = current[:insert_at].rstrip()
        after = current[insert_at:].lstrip()
        if before and not before.endswith((".", "!", "?", ";", ":")):
            before += "."
        parts: List[str] = []
        if before:
            parts.append(before)
        parts.append(sentence)
        out = " ".join(part for part in parts if part).strip()
        if after:
            if out and not out.endswith(" "):
                out += " "
            out += after
        marker = {
            "chunk": str(chunk or "").strip(),
            "left_anchor": str(left_anchor or "").strip(),
            "right_anchor": str(right_anchor or "").strip(),
        }
        return out, marker, True

    @classmethod
    def _apply_missing_findings_in_template_order(
        cls,
        current_text: str,
        base_text: str,
        full_text: str,
        apply_meta: List[Dict[str, str]],
        pairs: Optional[List[Dict[str, str]]] = None,
    ) -> Tuple[str, List[str]]:
        current = str(current_text or "")
        full_chunks = cls._split_chunks(full_text)
        if not full_chunks:
            return current, []

        base_keys = {cls._normalize_chunk(item) for item in cls._split_chunks(base_text)}
        applied_replace_keys = {
            cls._normalize_chunk(str((pair or {}).get("new", "") or ""))
            for pair in list(apply_meta or [])
            if str((pair or {}).get("old", "") or "").strip()
        }
        all_pairs = list(pairs or [])
        applied_keys = {
            (
                cls._normalize_chunk(str((pair or {}).get("old", "") or "")),
                cls._normalize_chunk(str((pair or {}).get("new", "") or "")),
                str((pair or {}).get("prefix", "") or ""),
                str((pair or {}).get("suffix", "") or ""),
            )
            for pair in list(apply_meta or [])
        }
        skip_full_chunk_keys = set()
        for pair in all_pairs:
            old_raw = str((pair or {}).get("old", "") or "").strip()
            new_raw = str((pair or {}).get("new", "") or "")
            prefix = str((pair or {}).get("prefix", "") or "")
            suffix = str((pair or {}).get("suffix", "") or "")
            if not new_raw:
                continue
            if prefix:
                full_candidate_key = cls._normalize_chunk(f"{prefix}{new_raw}{suffix}")
                if full_candidate_key:
                    skip_full_chunk_keys.add(full_candidate_key)

        markers: List[str] = []

        for idx, chunk in enumerate(full_chunks):
            key = cls._normalize_chunk(chunk)
            if not key or key in base_keys:
                continue
            if key in applied_replace_keys:
                continue
            if key in skip_full_chunk_keys:
                continue
            if cls._contains_chunk(current, chunk):
                continue

            left_anchor = ""
            for pos in range(idx - 1, -1, -1):
                candidate = full_chunks[pos]
                if cls._contains_chunk(current, candidate):
                    left_anchor = candidate
                    break
            right_anchor = ""
            for pos in range(idx + 1, len(full_chunks)):
                candidate = full_chunks[pos]
                if cls._contains_chunk(current, candidate):
                    right_anchor = candidate
                    break

            inserted_text, marker_payload, inserted = cls._insert_chunk_with_anchors(
                current,
                chunk,
                left_anchor,
                right_anchor,
            )
            if not inserted:
                continue
            current = inserted_text
            markers.append(cls._encode_chunk_marker(marker_payload))

        for pair in all_pairs:
            old_raw = str((pair or {}).get("old", "") or "").strip()
            new_raw = str((pair or {}).get("new", "") or "").strip()
            prefix = str((pair or {}).get("prefix", "") or "")
            suffix = str((pair or {}).get("suffix", "") or "")
            if old_raw or not new_raw:
                continue
            marker_key = (
                cls._normalize_chunk(old_raw),
                cls._normalize_chunk(new_raw),
                prefix,
                suffix,
            )
            if marker_key in applied_keys:
                continue
            candidate_chunk = new_raw.strip(" \t\r\n,.;:!?-\u2013\u2014")
            if not candidate_chunk:
                continue
            if cls._contains_chunk(current, candidate_chunk):
                continue
            left_anchor = prefix.rstrip() if prefix else ""
            right_anchor = suffix.lstrip() if suffix else ""
            inserted_text, marker_payload, inserted = cls._insert_chunk_with_anchors(
                current,
                candidate_chunk,
                left_anchor,
                right_anchor,
            )
            if not inserted:
                continue
            current = inserted_text
            markers.append(cls._encode_chunk_marker(marker_payload))

        return current, markers

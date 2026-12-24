from __future__ import annotations

from typing import Dict, List, Tuple

from endohelper.ui.protocol_controller_findings_chunks_markers_runtime_insert import (
    ProtocolControllerFindingsChunkMarkersRuntimeInsertMixin,
)


class ProtocolControllerFindingsChunkMarkersRuntimeCleanupMixin(
    ProtocolControllerFindingsChunkMarkersRuntimeInsertMixin
):
    @classmethod
    def _remove_chunk_marker_item(cls, text: str, marker: Dict[str, str]) -> str:
        current = str(text or "").rstrip()
        chunk = str((marker or {}).get("chunk", "") or "").strip()
        if not current or not chunk:
            return current

        removed_exact = cls._remove_known_chunks(current, [chunk])
        if removed_exact != current:
            return removed_exact

        chunks = cls._split_chunks(current)
        if not chunks:
            return current

        left_anchor = str((marker or {}).get("left_anchor", "") or "").strip()
        right_anchor = str((marker or {}).get("right_anchor", "") or "").strip()
        left_key = cls._normalize_chunk(left_anchor)
        right_key = cls._normalize_chunk(right_anchor)

        left_idx = -1
        right_idx = len(chunks)
        if left_key:
            for idx, item in enumerate(chunks):
                item_key = cls._normalize_chunk(item)
                if item_key == left_key or left_key in item_key or item_key in left_key:
                    left_idx = idx
        if right_key:
            for idx, item in enumerate(chunks):
                item_key = cls._normalize_chunk(item)
                if item_key == right_key or right_key in item_key or item_key in right_key:
                    right_idx = idx
                    break

        start_idx = left_idx + 1 if left_idx >= 0 else 0
        end_idx = right_idx if right_idx >= 0 else len(chunks)
        if end_idx < start_idx:
            start_idx = 0
            end_idx = len(chunks)

        best_idx = -1
        best_score = 0.0
        for idx in range(start_idx, min(end_idx, len(chunks))):
            score = cls._chunk_similarity(chunk, chunks[idx])
            if score > best_score:
                best_score = score
                best_idx = idx

        if best_idx < 0 or best_score < 0.30:
            return current

        kept = [item for idx, item in enumerate(chunks) if idx != best_idx]
        if not kept:
            return ""
        merged = ". ".join(kept).strip()
        if current.rstrip().endswith(".") and not merged.endswith("."):
            merged += "."
        return merged

    @classmethod
    def _remove_chunk_markers(cls, text: str, markers: List[Dict[str, str]]) -> str:
        current = str(text or "")
        for marker in list(markers or []):
            current = cls._remove_chunk_marker_item(current, marker)
        return current

    @classmethod
    def _remove_previous_auto_findings(cls, current_text: str, prev_items: List[str], prev_suffix: str) -> str:
        current = str(current_text or "").rstrip()
        suffix = str(prev_suffix or "")
        if suffix and current.endswith(suffix):
            return current[: -len(suffix)].rstrip()
        reverse_pairs: List[Dict[str, str]] = []
        chunk_markers: List[Dict[str, str]] = []
        plain_items: List[str] = []
        for raw_item in list(prev_items or []):
            raw_value = str(raw_item or "")
            parsed_pair = cls._decode_pair_marker(raw_value)
            if parsed_pair:
                reverse_pairs.append(
                    {
                        "old": str(parsed_pair.get("new", "") or ""),
                        "new": str(parsed_pair.get("old", "") or ""),
                        "prefix": str(parsed_pair.get("prefix", "") or ""),
                        "suffix": str(parsed_pair.get("suffix", "") or ""),
                    }
                )
                fallback_phrase = str(parsed_pair.get("new", "") or "").strip(" \t\r\n,.;:!?-\u2013\u2014")
                if fallback_phrase:
                    plain_items.append(fallback_phrase)
                    for token in sorted(cls._token_set(fallback_phrase), key=len, reverse=True)[:2]:
                        if len(token) >= 4:
                            plain_items.append(token)
                continue
            parsed_chunk = cls._decode_chunk_marker(raw_value)
            if parsed_chunk:
                chunk_markers.append(parsed_chunk)
                fallback_chunk = str(parsed_chunk.get("chunk", "") or "").strip(" \t\r\n,.;:!?-\u2013\u2014")
                if fallback_chunk:
                    plain_items.append(fallback_chunk)
                    for token in sorted(cls._token_set(fallback_chunk), key=len, reverse=True)[:2]:
                        if len(token) >= 4:
                            plain_items.append(token)
                continue
            plain_items.append(raw_value)
        if reverse_pairs:
            reverted, _applied = cls._revert_replacement_pairs_in_manual(current, reverse_pairs)
            if reverted:
                current = reverted
        if chunk_markers:
            current = cls._remove_chunk_markers(current, chunk_markers)
        return cls._remove_known_chunks(current, plain_items)

    @classmethod
    def _append_findings_to_manual(cls, manual_text: str, findings: List[str]) -> Tuple[str, List[str], str]:
        manual = str(manual_text or "").rstrip()
        if not findings:
            return manual, [], ""
        existing = {cls._normalize_chunk(item) for item in cls._split_chunks(manual)}
        appended: List[str] = []
        for item in findings:
            key = cls._normalize_chunk(item)
            if not key or key in existing:
                continue
            existing.add(key)
            appended.append(item)
        if not appended:
            return manual, [], ""

        suffix_body = "; ".join(appended)
        if not manual:
            return suffix_body, appended, suffix_body
        separator = " " if manual.endswith((".", "!", "?", ";", ":", ",")) else ". "
        suffix = f"{separator}{suffix_body}"
        return f"{manual}{suffix}", appended, suffix

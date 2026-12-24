from __future__ import annotations

import json
import re
from typing import Dict, List, Optional, Tuple

from endohelper.ui.protocol_controller_findings_chunks_base import (
    ProtocolControllerFindingsChunksBaseMixin,
)


class ProtocolControllerFindingsChunkMarkersCodecMixin(ProtocolControllerFindingsChunksBaseMixin):
    @classmethod
    def _encode_pair_marker(cls, pair: Dict[str, str]) -> str:
        payload = {
            "old": str((pair or {}).get("old", "") or ""),
            "new": str((pair or {}).get("new", "") or ""),
            "prefix": str((pair or {}).get("prefix", "") or ""),
            "suffix": str((pair or {}).get("suffix", "") or ""),
        }
        try:
            return cls._PAIR_MARKER_PREFIX + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        except Exception:
            return cls._PAIR_MARKER_PREFIX

    @classmethod
    def _decode_pair_marker(cls, item: str) -> Optional[Dict[str, str]]:
        raw = str(item or "")
        if not raw.startswith(cls._PAIR_MARKER_PREFIX):
            return None
        payload_text = raw[len(cls._PAIR_MARKER_PREFIX) :]
        if not payload_text:
            return None
        try:
            payload = json.loads(payload_text)
        except Exception:
            return None
        if not isinstance(payload, dict):
            return None
        return {
            "old": str(payload.get("old", "") or ""),
            "new": str(payload.get("new", "") or ""),
            "prefix": str(payload.get("prefix", "") or ""),
            "suffix": str(payload.get("suffix", "") or ""),
        }

    @classmethod
    def _encode_chunk_marker(cls, payload: Dict[str, str]) -> str:
        raw = {
            "chunk": str((payload or {}).get("chunk", "") or ""),
            "left_anchor": str((payload or {}).get("left_anchor", "") or ""),
            "right_anchor": str((payload or {}).get("right_anchor", "") or ""),
        }
        try:
            return cls._CHUNK_MARKER_PREFIX + json.dumps(raw, ensure_ascii=False, separators=(",", ":"))
        except Exception:
            return cls._CHUNK_MARKER_PREFIX

    @classmethod
    def _decode_chunk_marker(cls, item: str) -> Optional[Dict[str, str]]:
        raw = str(item or "")
        if not raw.startswith(cls._CHUNK_MARKER_PREFIX):
            return None
        payload_text = raw[len(cls._CHUNK_MARKER_PREFIX) :]
        if not payload_text:
            return None
        try:
            payload = json.loads(payload_text)
        except Exception:
            return None
        if not isinstance(payload, dict):
            return None
        return {
            "chunk": str(payload.get("chunk", "") or ""),
            "left_anchor": str(payload.get("left_anchor", "") or ""),
            "right_anchor": str(payload.get("right_anchor", "") or ""),
        }

    @classmethod
    def _contains_chunk(cls, text: str, chunk: str) -> bool:
        source = str(text or "")
        target = str(chunk or "").strip()
        if not source.strip() or not target:
            return False
        target_key = cls._normalize_chunk(target)
        if not target_key:
            return False
        if target_key in {cls._normalize_chunk(item) for item in cls._split_chunks(source)}:
            return True
        return bool(re.search(re.escape(target), source, flags=re.IGNORECASE))

    @classmethod
    def _find_chunk_span(cls, text: str, chunk: str) -> Optional[Tuple[int, int]]:
        source = str(text or "")
        target = str(chunk or "").strip()
        if not source or not target:
            return None
        match = re.search(re.escape(target), source, flags=re.IGNORECASE)
        if match:
            return match.start(), match.end()
        relaxed = r"\s+".join(re.escape(part) for part in re.split(r"\s+", target) if part)
        if not relaxed:
            return None
        match = re.search(relaxed, source, flags=re.IGNORECASE)
        if not match:
            return None
        return match.start(), match.end()

    @staticmethod
    def _ensure_sentence_tail(chunk: str) -> str:
        text = str(chunk or "").strip()
        if not text:
            return ""
        if text.endswith((".", "!", "?", ";")):
            return text
        return text + "."

    @staticmethod
    def _token_set(value: str) -> set:
        return {token for token in re.findall(r"\w+", str(value or "").casefold(), flags=re.UNICODE) if token}

    @classmethod
    def _chunk_similarity(cls, left: str, right: str) -> float:
        left_key = cls._normalize_chunk(left)
        right_key = cls._normalize_chunk(right)
        if not left_key or not right_key:
            return 0.0
        if left_key == right_key:
            return 1.0
        left_tokens = cls._token_set(left_key)
        right_tokens = cls._token_set(right_key)
        if not left_tokens or not right_tokens:
            return 0.0
        return len(left_tokens & right_tokens) / float(len(left_tokens))

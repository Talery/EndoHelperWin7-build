from __future__ import annotations

import re
from typing import Dict, List


class ProtocolControllerFindingsChunksBaseMixin:
    @staticmethod
    def _normalize_chunk(value: str) -> str:
        text = str(value or "").strip().casefold()
        text = re.sub(r"\s+", " ", text)
        text = text.strip(" \t\r\n,.;:!?")
        return text

    @staticmethod
    def _split_chunks(value: str) -> list:
        text = str(value or "").replace("\r", "\n")
        if not text.strip():
            return []
        parts = re.split(r"\n+|(?<=[.!?;])\s+", text)
        out = []
        for part in parts:
            chunk = re.sub(r"\s+", " ", str(part or "")).strip(" \t\r\n,.;")
            if chunk:
                out.append(chunk)
        return out

    @classmethod
    def _extract_findings_chunks(cls, base_text: str, full_text: str) -> list:
        base = str(base_text or "").strip()
        full = str(full_text or "").strip()
        if not full:
            return []
        if not base:
            return cls._split_chunks(full)

        if full.startswith(base):
            tail = full[len(base) :].strip(" \t\r\n,.;:-")
            if tail:
                return cls._split_chunks(tail)
            return []

        base_chunks = {cls._normalize_chunk(item) for item in cls._split_chunks(base)}
        out = []
        for item in cls._split_chunks(full):
            key = cls._normalize_chunk(item)
            if not key or key in base_chunks:
                continue
            out.append(item)
        return out

    @classmethod
    def _merge_manual_with_findings(cls, manual_text: str, base_text: str, full_text: str) -> str:
        manual = str(manual_text or "").rstrip()
        findings = cls._extract_findings_chunks(base_text, full_text)
        if not findings:
            return manual
        if not manual:
            return str(full_text or "").strip()

        existing = {cls._normalize_chunk(item) for item in cls._split_chunks(manual)}
        to_add = []
        for item in findings:
            key = cls._normalize_chunk(item)
            if not key or key in existing:
                continue
            existing.add(key)
            to_add.append(item)
        if not to_add:
            return manual

        suffix = "; ".join(to_add)
        separator = " " if manual.endswith((".", "!", "?", ";", ":", ",")) else ". "
        return f"{manual}{separator}{suffix}"

    @classmethod
    def _remove_known_chunks(cls, text: str, known_chunks: List[str]) -> str:
        if not known_chunks:
            return str(text or "").rstrip()
        counts: Dict[str, int] = {}
        for chunk in known_chunks:
            key = cls._normalize_chunk(chunk)
            if not key:
                continue
            counts[key] = counts.get(key, 0) + 1
        if not counts:
            return str(text or "").rstrip()

        source_text = str(text or "")
        removed_by_chunks = False
        kept: List[str] = []
        for item in cls._split_chunks(source_text):
            key = cls._normalize_chunk(item)
            if key and counts.get(key, 0) > 0:
                counts[key] -= 1
                removed_by_chunks = True
                continue
            kept.append(item)
        if removed_by_chunks:
            if not kept:
                return ""
            merged = ". ".join(kept).strip()
            if source_text.rstrip().endswith(".") and not merged.endswith("."):
                merged += "."
            return merged

        # Fallback for edited manual text: remove known findings even when they are
        # embedded inside a sentence and not split as a separate chunk.
        result = source_text
        for chunk in known_chunks:
            phrase = str(chunk or "").strip()
            if not phrase:
                continue
            pattern = re.compile(rf"(?<!\w){re.escape(phrase)}(?!\w)", flags=re.IGNORECASE)
            result = pattern.sub("", result, count=1)

        result = re.sub(r"\s+", " ", result)
        result = re.sub(r"\s+([,.;:!?])", r"\1", result)
        result = re.sub(r"([,;:])\1+", r"\1", result)
        result = re.sub(r"\(\s*\)", "", result)
        result = re.sub(r"\s+([)\]])", r"\1", result)
        result = re.sub(r"([(\[])\s+", r"\1", result)
        result = re.sub(r"([,;:])\s*[-\u2013\u2014]\s*([,.;:!?])", r"\1 \2", result)
        result = re.sub(r"\s+[-\u2013\u2014]\s*([,.;:!?])", r" \1", result)
        return result.strip()

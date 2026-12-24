from __future__ import annotations

import logging
import re
from typing import Dict, List, Tuple

from endohelper.ui.protocol_controller_findings_replacements_diff import (
    ProtocolControllerFindingsReplacementsDiffMixin,
)

LOGGER = logging.getLogger("endohelper.ui.protocol_controller")


class ProtocolControllerFindingsReplacementsApplyMixin(ProtocolControllerFindingsReplacementsDiffMixin):
    @staticmethod
    def _join_anchored_parts(prefix: str, middle: str, suffix: str) -> str:
        left = str(prefix or "")
        center = str(middle or "")
        right = str(suffix or "")
        if left and center:
            if (
                not left[-1].isspace()
                and not center[0].isspace()
                and center[0] not in ",.;:!?)]}"
                and left[-1] not in "([{/"
            ):
                center = " " + center
        if center and right:
            if (
                not center[-1].isspace()
                and not right[0].isspace()
                and right[0] not in ",.;:!?)]}"
                and center[-1] not in "([{/"
            ):
                right = " " + right
        return f"{left}{center}{right}"

    @staticmethod
    def _cleanup_anchored_replacement_result(text: str) -> str:
        updated = str(text or "")
        updated = re.sub(r"([^\s])([\(\[])", r"\1 \2", updated)
        updated = re.sub(r"\s+", " ", updated)
        updated = re.sub(r"\s+([,.;:!?])", r"\1", updated)
        updated = re.sub(r"([,;:])\1+", r"\1", updated)
        updated = re.sub(r"\(\s*\)", "", updated)
        updated = re.sub(r"\s+([)\]])", r"\1", updated)
        updated = re.sub(r"([(\[])\s+", r"\1", updated)
        return updated.strip()

    @classmethod
    def _replace_anchored_segment_after_prefix(
        cls,
        text: str,
        anchor: str,
        old_fragment: str,
        new_fragment: str,
    ) -> str:
        current = str(text or "")
        anchor_text = str(anchor or "").rstrip()
        old_text = str(old_fragment or "").strip()
        if not current or not anchor_text or not old_text:
            return current

        anchor_match = re.search(re.escape(anchor_text), current, flags=re.IGNORECASE)
        if not anchor_match:
            return current

        tail = current[anchor_match.end() :]
        if not tail:
            return current

        stop_match = re.search(r"\s\(|[\n.!?;]", tail)
        candidate_end = stop_match.start() if stop_match else len(tail)
        candidate = tail[:candidate_end]
        if not candidate.strip():
            return current

        old_key = cls._normalize_chunk(old_text)
        candidate_key = cls._normalize_chunk(candidate)
        if not old_key or not candidate_key:
            return current
        if old_key not in candidate_key and cls._chunk_similarity(old_text, candidate) < 0.60:
            return current

        updated = cls._join_anchored_parts(current[: anchor_match.end()], str(new_fragment or ""), tail[candidate_end:])
        return cls._cleanup_anchored_replacement_result(updated)

    @classmethod
    def _replace_segment_between_anchors(
        cls,
        text: str,
        prefix: str,
        suffix: str,
        expected_fragment: str,
        new_fragment: str,
    ) -> str:
        current = str(text or "")
        prefix_text = str(prefix or "")
        suffix_text = str(suffix or "")
        expected_text = str(expected_fragment or "").strip()
        if not current or not prefix_text or not suffix_text:
            return current

        pattern = re.compile(re.escape(prefix_text) + r"(.*?)" + re.escape(suffix_text), flags=re.DOTALL | re.IGNORECASE)
        match = pattern.search(current)
        if not match:
            return current

        middle = match.group(1)
        if expected_text:
            expected_key = cls._normalize_chunk(expected_text)
            middle_key = cls._normalize_chunk(middle)
            if expected_key and middle_key:
                if expected_key not in middle_key and cls._chunk_similarity(expected_text, middle) < 0.30:
                    return current

        replacement = cls._join_anchored_parts(prefix_text, str(new_fragment or ""), suffix_text)
        updated = current[: match.start()] + replacement + current[match.end() :]
        return cls._cleanup_anchored_replacement_result(updated)

    @classmethod
    def _remove_anchored_inserted_phrase(
        cls,
        text: str,
        anchor: str,
        old_fragment: str,
    ) -> str:
        current = str(text or "")
        anchor_text = str(anchor or "").rstrip()
        old_text = str(old_fragment or "").strip()
        if not current or not anchor_text or not old_text:
            return current

        anchor_match = re.search(re.escape(anchor_text), current, flags=re.IGNORECASE)
        if not anchor_match:
            return current

        tail = current[anchor_match.end() :]
        if not tail:
            return current

        stop_match = re.search(r"\s\(|[\n.!?;]", tail)
        candidate_end = stop_match.start() if stop_match else len(tail)
        candidate = tail[:candidate_end]
        if not candidate.strip():
            return current

        old_key = cls._normalize_chunk(old_text)
        candidate_key = cls._normalize_chunk(candidate)
        if not old_key or not candidate_key:
            return current
        if old_key not in candidate_key and cls._chunk_similarity(old_text, candidate) < 0.60:
            return current

        updated = cls._join_anchored_parts(current[: anchor_match.end()], "", tail[candidate_end:])
        return cls._cleanup_anchored_replacement_result(updated)

    @classmethod
    def _apply_replacement_pairs_to_manual(
        cls,
        manual_text: str,
        pairs: List[Dict[str, str]],
    ) -> Tuple[str, List[Dict[str, str]]]:
        manual = str(manual_text or "")
        if not manual or not pairs:
            return "", []
        result = manual
        changed = False
        applied: List[Dict[str, str]] = []
        for pair in pairs:
            old_fragment = str((pair or {}).get("old", "") or "")
            new_fragment = str((pair or {}).get("new", "") or "")
            prefix = str((pair or {}).get("prefix", "") or "")
            suffix = str((pair or {}).get("suffix", "") or "")
            has_anchor = bool(prefix or suffix)
            old_raw = old_fragment
            new_raw = new_fragment
            if not old_raw and not new_raw:
                continue

            full_old = f"{prefix}{old_raw}{suffix}"
            full_new = f"{prefix}{new_raw}{suffix}"
            if full_old and full_old in result:
                result = result.replace(full_old, full_new, 1)
                changed = True
                applied.append(dict(pair or {}))
                continue

            old_trim = old_raw.strip()
            new_trim = new_raw.strip()

            if has_anchor and prefix and suffix:
                pattern = re.compile(re.escape(prefix) + r"(.*?)" + re.escape(suffix), flags=re.DOTALL)
                match = pattern.search(result)
                if match:
                    start, end = match.span()
                    middle = match.group(1)
                    if old_raw:
                        middle_new = middle.replace(old_raw, new_raw, 1) if old_raw in middle else new_raw
                    else:
                        middle_new = middle + new_raw
                    result = result[:start] + prefix + middle_new + suffix + result[end:]
                    changed = True
                    applied.append(dict(pair or {}))
                    continue
            if has_anchor and prefix and not suffix and old_raw and new_raw:
                replaced = cls._replace_anchored_segment_after_prefix(result, prefix, old_raw, new_raw)
                if replaced != result:
                    LOGGER.debug("[FIX] replace anchored segment anchor=%r old=%r new=%r", prefix, old_raw, new_raw)
                    result = replaced
                    changed = True
                    applied.append(dict(pair or {}))
                    continue
            if has_anchor and prefix and not suffix and old_raw and not new_raw:
                trimmed = cls._remove_anchored_inserted_phrase(result, prefix, old_raw)
                if trimmed != result:
                    LOGGER.debug("[FIX] remove anchored insertion anchor=%r old=%r", prefix, old_raw)
                    result = trimmed
                    changed = True
                    applied.append(dict(pair or {}))
                    continue
            if has_anchor and prefix and not suffix and new_raw:
                pos = result.find(prefix)
                if pos >= 0:
                    ins = pos + len(prefix)
                    result = f"{result[:ins]}{new_raw}{result[ins:]}"
                    changed = True
                    applied.append(dict(pair or {}))
                    continue
                anchor = prefix.rstrip()
                new_trim = new_raw.strip()
                if anchor:
                    if new_trim:
                        already_pattern = re.compile(
                            re.escape(anchor) + r"\s+" + re.escape(new_trim),
                            flags=re.IGNORECASE,
                        )
                        if already_pattern.search(result):
                            LOGGER.debug("[FIX] skip duplicate anchor replacement anchor=%r new=%r", anchor, new_trim)
                            continue
                    anchor_pattern = re.compile(
                        r"(" + re.escape(anchor) + r")(\s*)([.,;:!?])?",
                        flags=re.IGNORECASE,
                    )
                    anchor_match = anchor_pattern.search(result)
                    if anchor_match:
                        punct_start = anchor_match.start(3) if anchor_match.group(3) else -1
                        insert_at = punct_start if punct_start >= 0 else anchor_match.end(0)
                        insert_value = new_trim if new_trim else new_raw
                        if insert_value:
                            LOGGER.debug("[FIX] apply anchor replacement anchor=%r insert=%r", anchor, insert_value)
                            result = f"{result[:insert_at]} {insert_value}{result[insert_at:]}"
                            changed = True
                            applied.append(dict(pair or {}))
                            continue
                new_lead = new_raw.lstrip().casefold()
                if new_lead.startswith(("и ", "and ")):
                    prefix_tokens = [token for token in re.split(r"\s+", prefix.strip()) if token]
                    fuzzy_applied = False
                    for tail_size in range(min(8, len(prefix_tokens)), 1, -1):
                        tail = " ".join(prefix_tokens[-tail_size:])
                        if not tail:
                            continue
                        low_pos = result.casefold().find(tail.casefold())
                        if low_pos < 0:
                            continue
                        insert_at = low_pos + len(tail)
                        result = f"{result[:insert_at]}{new_raw}{result[insert_at:]}"
                        changed = True
                        applied.append(dict(pair or {}))
                        fuzzy_applied = True
                        break
                    if fuzzy_applied:
                        continue
            if has_anchor and suffix and not prefix and new_raw:
                pos = result.find(suffix)
                if pos >= 0:
                    result = f"{result[:pos]}{new_raw}{result[pos:]}"
                    changed = True
                    applied.append(dict(pair or {}))
                    continue

            if has_anchor:
                if old_trim:
                    pattern = re.compile(re.escape(old_trim), flags=re.IGNORECASE)
                    matches = list(pattern.finditer(result))
                    if len(matches) == 1:
                        start, end = matches[0].span()
                        replacement = new_trim if new_trim else new_raw
                        result = result[:start] + replacement + result[end:]
                        changed = True
                        applied.append(dict(pair or {}))
                continue

            if old_raw and old_raw in result:
                result = result.replace(old_raw, new_raw, 1)
                changed = True
                applied.append(dict(pair or {}))
                continue

            if old_trim and old_trim in result:
                result = result.replace(old_trim, new_trim, 1)
                changed = True
                applied.append(dict(pair or {}))
                continue

            if old_trim:
                pattern = re.compile(re.escape(old_trim), flags=re.IGNORECASE)
                replaced, count = pattern.subn(new_trim, result, count=1)
                if count > 0:
                    result = replaced
                    changed = True
                    applied.append(dict(pair or {}))
                    continue

        return (result if changed else ""), applied

    @classmethod
    def _revert_replacement_pairs_in_manual(
        cls,
        manual_text: str,
        pairs: List[Dict[str, str]],
    ) -> Tuple[str, List[Dict[str, str]]]:
        manual = str(manual_text or "")
        if not manual or not pairs:
            return "", []

        result = manual
        changed = False
        applied: List[Dict[str, str]] = []
        for pair in pairs:
            current = result
            old_fragment = str((pair or {}).get("old", "") or "")
            new_fragment = str((pair or {}).get("new", "") or "")
            prefix = str((pair or {}).get("prefix", "") or "")
            suffix = str((pair or {}).get("suffix", "") or "")

            if prefix and suffix:
                reverted = cls._replace_segment_between_anchors(current, prefix, suffix, old_fragment, new_fragment)
                if reverted != current:
                    result = reverted
                    changed = True
                    applied.append(dict(pair or {}))
                    continue

            if prefix and old_fragment:
                reverted = cls._replace_anchored_segment_after_prefix(current, prefix, old_fragment, new_fragment)
                if reverted != current:
                    result = reverted
                    changed = True
                    applied.append(dict(pair or {}))
                    continue

            reverted, reverted_pairs = cls._apply_replacement_pairs_to_manual(current, [pair])
            if reverted:
                result = reverted
                changed = True
                applied.extend(reverted_pairs)

        return (result if changed else ""), applied

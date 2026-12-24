from __future__ import annotations

from typing import Dict, Iterable, List, Set, Tuple

from endohelper.engines.word_com_error_types import WORD_COM_OPERATION_ERRORS
from endohelper.engines.placeholders import (
    extract_placeholder_keys,
    normalize_fields,
    placeholder_tokens,
)

_WORD_REPLACE_MAX = 250  # Word Find/Replace ReplaceWith limit (~255 chars); keep safe margin.


def _safe_execute_find_replace_bulk(rng, pairs: Iterable[Tuple[str, str]]) -> None:
    for find_text, replace_with in pairs:
        cursor = rng.Duplicate
        find = cursor.Find
        find.ClearFormatting()
        find.Replacement.ClearFormatting()
        find.Execute(
            FindText=find_text,
            MatchCase=False,
            MatchWholeWord=False,
            MatchWildcards=False,
            MatchSoundsLike=False,
            MatchAllWordForms=False,
            Forward=True,
            Wrap=0,  # wdFindStop — stay within the supplied range
            Format=False,
            ReplaceWith=replace_with,
            Replace=2,
        )


def _safe_execute_find_replace_long(rng, find_text: str, replace_with: str) -> None:
    # Assign Range.Text for values longer than Word's ReplaceWith limit.
    cursor = rng.Duplicate
    find = cursor.Find
    find.ClearFormatting()
    find.Replacement.ClearFormatting()
    while find.Execute(
        FindText=find_text, MatchCase=False, MatchWholeWord=False,
        MatchWildcards=False, MatchSoundsLike=False, MatchAllWordForms=False,
        Forward=True, Wrap=0, Format=False,
    ):
        cursor.Text = replace_with
        if cursor.End >= rng.End:
            break
        cursor.SetRange(cursor.End, rng.End)


def _extract_placeholders_from_text(text: str) -> Set[str]:
    return extract_placeholder_keys(text)


def _split_replacement_pairs(
    keys: Iterable[str],
    fields: Dict[str, str],
) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]]]:
    # Split replacements by Word short/long limits for safer Find/Replace strategy.
    pairs: List[Tuple[str, str]] = []
    long_pairs: List[Tuple[str, str]] = []
    for key in keys:
        value = fields.get(key, "")
        for placeholder in placeholder_tokens(key):
            if len(value) > _WORD_REPLACE_MAX:
                long_pairs.append((placeholder, value))
            else:
                pairs.append((placeholder, value))
    return pairs, long_pairs


def _replace_placeholders_in_range(rng, keys: Iterable[str], fields: Dict[str, str]) -> None:
    keys = set(keys)
    pairs, long_pairs = _split_replacement_pairs(keys, fields)
    if pairs:
        _safe_execute_find_replace_bulk(rng, pairs)
    for find_text, replace_with in long_pairs:
        _safe_execute_find_replace_long(rng, find_text, replace_with)
    remaining = keys.intersection(_extract_placeholders_from_text(rng.Text))
    if remaining:
        raise ValueError("Word не заполнил поля шаблона: " + ", ".join(sorted(remaining)))


def _iter_header_footer_ranges(doc) -> Iterable[object]:
    try:
        for sec in doc.Sections:
            for idx in (1, 2, 3):
                try:
                    yield sec.Headers(idx).Range
                except WORD_COM_OPERATION_ERRORS:
                    pass
                try:
                    yield sec.Footers(idx).Range
                except WORD_COM_OPERATION_ERRORS:
                    pass
    except WORD_COM_OPERATION_ERRORS:
        return


def _iter_shapes_text_ranges(shapes) -> Iterable[object]:
    try:
        for shp in shapes:
            try:
                tf = shp.TextFrame
                if tf is not None and tf.HasText:
                    yield tf.TextRange
            except WORD_COM_OPERATION_ERRORS:
                pass
    except WORD_COM_OPERATION_ERRORS:
        return


def _iter_document_shape_ranges(doc) -> Iterable[object]:
    yield from _iter_shapes_text_ranges(getattr(doc, "Shapes", []))


def _iter_header_footer_shape_ranges(doc) -> Iterable[object]:
    try:
        for sec in doc.Sections:
            for idx in (1, 2, 3):
                for hf_getter in ("Headers", "Footers"):
                    try:
                        hf = getattr(sec, hf_getter)(idx)
                    except WORD_COM_OPERATION_ERRORS:
                        continue
                    yield from _iter_shapes_text_ranges(getattr(hf, "Shapes", []))
    except WORD_COM_OPERATION_ERRORS:
        return


def _iter_all_replace_ranges(doc) -> Iterable[object]:
    yield doc.Content
    yield from _iter_header_footer_ranges(doc)
    yield from _iter_document_shape_ranges(doc)
    yield from _iter_header_footer_shape_ranges(doc)


def _replace_placeholders_in_doc_range(
    rng,
    fields: Dict[str, str],
    field_keys: Set[str],
) -> None:
    txt = rng.Text
    keys = _extract_placeholders_from_text(txt)
    if not keys:
        return
    keys = keys.intersection(field_keys)
    if not keys:
        return
    _replace_placeholders_in_range(rng, keys, fields)


def _replace_placeholders_everywhere(doc, fields: Dict[str, str]) -> None:
    fields = normalize_fields(fields)
    if not fields:
        return
    field_keys = set(fields.keys())
    for rng in _iter_all_replace_ranges(doc):
        _replace_placeholders_in_doc_range(rng, fields, field_keys)


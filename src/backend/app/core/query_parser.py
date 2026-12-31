from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

from qdrant_client import models

# Matches inline negation clauses like:
#   "mountain lake without snow"
#   "street no cars"
#   "forest -fog -rain"
_WITHOUT_PATTERN = re.compile(
    r"\b(?:without|excluding|except|no)\s+([a-zA-Z0-9\s\-]+?)(?=(?:\s+(?:without|excluding|except|no)\b|,|;|\s+-\w|$))",
    flags=re.IGNORECASE,
)
_DASH_TOKEN_PATTERN = re.compile(r"(?:^|\s)-([a-zA-Z0-9_]{2,32})\b")
_WORD_PATTERN = re.compile(r"[a-z0-9]{2,32}")

_STOPWORDS = frozenset(
    {
        "the",
        "and",
        "with",
        "for",
        "from",
        "that",
        "this",
        "into",
        "onto",
        "over",
        "under",
        "near",
        "photo",
        "image",
        "picture",
    }
)

# Deterministic 2^20 hash vocabulary space for Qdrant SparseVector + Modifier.IDF
_SPARSE_HASH_SPACE = 1_048_576


@dataclass(frozen=True)
class ParsedTextQuery:
    positive_text: str
    negative_concepts: list[str]


def parse_multimodal_text_query(
    raw_text: str | None,
    explicit_negative_text: str | None = None,
) -> ParsedTextQuery:
    """Extract inline negation concepts ('without X', 'no X', '-X') and merge with explicit negatives."""
    negatives: list[str] = []
    cleaned = (raw_text or "").strip()

    if cleaned:
        for match in _DASH_TOKEN_PATTERN.finditer(cleaned):
            negatives.append(match.group(1).strip().lower())
        cleaned = _DASH_TOKEN_PATTERN.sub(" ", cleaned)

        for match in _WITHOUT_PATTERN.finditer(cleaned):
            phrase = match.group(1).strip(" ,.;:-").lower()
            if phrase:
                negatives.append(phrase)
        cleaned = _WITHOUT_PATTERN.sub(" ", cleaned)
        cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,.;")

    if explicit_negative_text and explicit_negative_text.strip():
        for part in re.split(r"[,;]+", explicit_negative_text.strip()):
            phrase = part.strip().lower()
            if phrase:
                negatives.append(phrase)

    # Preserve insertion order while deduplicating
    seen: set[str] = set()
    unique_negatives: list[str] = []
    for item in negatives:
        if item and item not in seen:
            seen.add(item)
            unique_negatives.append(item)

    return ParsedTextQuery(positive_text=cleaned, negative_concepts=unique_negatives)


def build_sparse_bm25_vector(
    text: str,
    *,
    field_weights: dict[str, float] | None = None,
) -> models.SparseVector:
    """Convert text (or weighted metadata fields) into a deterministic SparseVector for Qdrant Modifier.IDF."""
    tf_map: dict[int, float] = {}

    if field_weights is None:
        sources = [(text, 1.0)]
    else:
        sources = list(field_weights.items())

    for content, weight in sources:
        if not content or weight <= 0.0:
            continue
        for token in _WORD_PATTERN.findall(content.lower()):
            if token in _STOPWORDS:
                continue
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=4).digest()
            idx = int.from_bytes(digest, "little") % _SPARSE_HASH_SPACE
            tf_map[idx] = tf_map.get(idx, 0.0) + float(weight)

    if not tf_map:
        return models.SparseVector(indices=[], values=[])

    items = sorted(tf_map.items())
    return models.SparseVector(
        indices=[k for k, _ in items],
        values=[v for _, v in items],
    )

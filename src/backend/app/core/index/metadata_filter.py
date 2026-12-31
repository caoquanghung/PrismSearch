from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from ...schemas.media import ImageRecord
from ...schemas.search import MetadataFilter


def build_filter_mask(records: Sequence[ImageRecord], flt: MetadataFilter) -> np.ndarray | None:
    """Build a boolean mask of shape (N,) for structured facet filtering, or None if unfiltered."""
    has_cat = bool(flt.categories)
    has_col = bool(flt.colors)
    has_asp = flt.aspect_bucket is not None
    has_tag = bool(flt.tags)

    if not (has_cat or has_col or has_asp or has_tag):
        return None

    cat_set = {c.lower() for c in flt.categories}
    col_set = set(flt.colors)
    tag_set = {t.lower() for t in flt.tags}

    mask = np.ones(len(records), dtype=bool)
    for idx, rec in enumerate(records):
        if has_cat and rec.category.lower() not in cat_set:
            mask[idx] = False
            continue
        if has_col and rec.dominant_color not in col_set:
            mask[idx] = False
            continue
        if has_asp and rec.aspect_bucket != flt.aspect_bucket:
            mask[idx] = False
            continue
        if has_tag:
            rec_tags = {t.lower() for t in rec.tags}
            if not tag_set.issubset(rec_tags):
                mask[idx] = False
                continue

    return mask

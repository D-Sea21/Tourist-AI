"""Catalog coverage, novelty, and content-space intra-list diversity."""
from __future__ import annotations

import math


def list_stats(indices, feature_similarity, train_counts, catalog_size):
    """Compute list coverage inputs, mean pairwise dissimilarity, and novelty."""
    if not indices: return 0.0, None, None
    distances = [1.0 - float(feature_similarity[a, b]) for i, a in enumerate(indices) for b in indices[i + 1:]]
    ild = sum(distances) / len(distances) if distances else None
    novelty = sum(-math.log2(max(1, int(train_counts[i])) / max(1, int(sum(train_counts)))) for i in indices) / len(indices)
    return len(set(indices)) / max(1, catalog_size), ild, novelty

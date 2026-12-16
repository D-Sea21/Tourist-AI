"""Per-user ranking metrics with explicit empty-ground-truth accounting."""
from __future__ import annotations

import math


def ranking_metrics(recommendations, relevant):
    """Compute precision, recall, NDCG, and MAP for one user and one K."""
    if not relevant: return {"precision": None, "recall": None, "ndcg": None, "map": None}
    hits = [1 if item in relevant else 0 for item in recommendations]
    precision = sum(hits) / max(1, len(recommendations))
    recall = sum(hits) / len(relevant)
    dcg = sum(hit / math.log2(i + 2) for i, hit in enumerate(hits))
    ideal = sum(1 / math.log2(i + 2) for i in range(min(len(relevant), len(hits))))
    seen = 0; ap = 0.0
    for i, hit in enumerate(hits, 1):
        if hit:
            seen += 1; ap += seen / i
    ap /= min(len(relevant), len(hits)) if hits else 1
    return {"precision": precision, "recall": recall, "ndcg": dcg / ideal if ideal else 0.0, "map": ap}

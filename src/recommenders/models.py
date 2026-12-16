"""Popularity, content, item-CF, and normalized hybrid recommenders."""
from __future__ import annotations

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.preprocessing import normalize

POSITIVE = {"like", "save", "visit"}


def fit_positive_matrix(events, user_index, item_index, weights=None):
    """Build a positive-only train matrix; views and ratings are excluded."""
    rows, cols, data = [], [], []
    weights = weights or {"like": 1.0, "save": 1.0, "visit": 1.0}
    for event in events:
        kind = event["event_type"]
        if kind in POSITIVE:
            rows.append(user_index[event["user_id"]]); cols.append(item_index[event["item_id"]]); data.append(float(weights[kind]))
    matrix = csr_matrix((data, (rows, cols)), shape=(len(user_index), len(item_index)), dtype=float)
    matrix.data[:] = 1.0  # binary implicit preference, preventing repeated events from inflating pairs
    return matrix


def row_minmax(values):
    """Normalize one score vector to [0, 1], returning zeros for ties."""
    values = np.asarray(values, dtype=float)
    if not values.size: return values
    lo, hi = float(values.min()), float(values.max())
    return (values - lo) / (hi - lo) if hi > lo else np.zeros_like(values)


class RecommenderSet:
    """Fit train-only recommenders and expose per-user score vectors."""
    def __init__(self, users, items, train_events, features, popularity_weights=None):
        self.users, self.items = users, items
        self.user_index = {row["user_id"]: i for i, row in enumerate(users)}
        self.item_index = {row["item_id"]: i for i, row in enumerate(items)}
        self.matrix = fit_positive_matrix(train_events, self.user_index, self.item_index)
        self.seen_history = {u: set() for u in self.user_index}
        for event in train_events:
            self.seen_history[event["user_id"]].add(self.item_index[event["item_id"]])
        self.features = features
        self.content_similarity = features @ features.T
        self.item_similarity = normalize(self.matrix.T, norm="l2", axis=1) @ normalize(self.matrix.T, norm="l2", axis=1).T
        # Explicitly drop self-similarity; similarity uses only train positive events.
        self.item_similarity.setdiag(0); self.item_similarity.eliminate_zeros()
        kinds = popularity_weights or {"like": 1.0, "save": 1.5, "visit": 2.0}
        self.popularity = np.zeros(len(items), dtype=float)
        self.weighted_popularity = np.zeros(len(items), dtype=float)
        for event in train_events:
            if event["event_type"] in POSITIVE:
                idx = self.item_index[event["item_id"]]
                self.popularity[idx] += 1
                self.weighted_popularity[idx] += kinds[event["event_type"]]
        self.user_histories = self.matrix.toarray()

    def scores(self, user_id, model, alpha=0.5, beta=0.15):
        """Return raw scores; hybrid components are min-max normalized per user."""
        u = self.user_index[user_id]
        history = self.user_histories[u]
        content = np.asarray(history @ self.content_similarity.toarray()).ravel()
        collaborative = np.asarray(history @ self.item_similarity.toarray()).ravel()
        popularity = self.weighted_popularity.copy()
        if model == "popularity_count": return self.popularity.copy()
        if model == "popularity_weighted": return self.weighted_popularity.copy()
        if model == "content": return content
        if model == "collaborative": return collaborative
        if model == "hybrid":
            return alpha * row_minmax(content) + (1.0 - alpha - beta) * row_minmax(collaborative) + beta * row_minmax(popularity)
        raise ValueError(f"Unknown model: {model}")


def recommend(scores, excluded_indices, k):
    """Rank unseen catalog items deterministically, returning at most k indices."""
    scores = np.asarray(scores, dtype=float).copy()
    if excluded_indices:
        scores[list(excluded_indices)] = -np.inf
    order = np.lexsort((np.arange(len(scores)), -scores))
    return [int(i) for i in order if np.isfinite(scores[i])][:k]

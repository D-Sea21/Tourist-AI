"""Provenance-aware content features built only from descriptive catalog fields."""
from __future__ import annotations

from typing import Any

from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import OneHotEncoder, normalize


def build_item_features(items: list[dict[str, Any]], sources: list[dict[str, Any]], weights=None):
    """Combine TF-IDF descriptive text and one-hot place/category fields."""
    supported = {}
    aliases = {"keywords": "tags", "name_en": "name", "label": "name", "city_en": "province"}
    for source in sources:
        fields = supported.setdefault(source["item_id"], set())
        fields.update(aliases.get(field, field) for field in source.get("fields_supported", "").split("|") if field)
    text = []
    categorical = []
    for item in items:
        # Null metadata contributes no tokens/categories; no inferred fields or prices.
        permitted = supported.get(item["item_id"], set())
        text.append(" ".join(str(item.get(key) or "") if key in permitted else "" for key in ("name", "description", "tags")))
        categorical.append([str(item.get(key) or "") if key in permitted else "" for key in ("category", "region", "province")])
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=12000, sublinear_tf=True)
    text_matrix = vectorizer.fit_transform(text)
    encoder = OneHotEncoder(handle_unknown="ignore", dtype=float)
    categorical_matrix = encoder.fit_transform(categorical)
    weights = weights or {"text_tfidf": 0.75, "categorical_one_hot": 0.5}
    features = hstack([text_matrix * weights["text_tfidf"], categorical_matrix * weights["categorical_one_hot"]]).tocsr()
    return normalize(features), vectorizer, encoder

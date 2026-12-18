"""Read-only demo data loader, explicit-profile builder, filters, and ranking."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.preprocessing import normalize

from src.features.item_features import build_item_features
from src.recommenders.models import RecommenderSet
from src.demo.visit_time import VisitWindow

ROOT = Path(__file__).resolve().parents[2]
POSITIVE = {"like", "save", "visit"}
REGION_MAP = {"Miền Bắc": "Bắc", "Miền Trung": "Trung", "Miền Nam": "Nam"}


def read_csv(path: Path) -> list[dict[str, str]]:
    """Read a project CSV without mutating it."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def load_catalog(path: Path | None = None) -> list[dict[str, str]]:
    """Load catalog v4 rows."""
    return read_csv(path or ROOT / "data/processed/tourism_catalog/items_v4.csv")


def price_status(item: dict[str, str], overlay: dict[str, str] | None = None) -> dict[str, Any]:
    """Return sourced price details without treating missing values as zero."""
    item = overlay or item
    raw = (item.get("ticket_price_min") or "").strip()
    source = (item.get("price_source_url") or "").strip()
    currency = (item.get("ticket_currency") or "").strip().upper()
    verification = (item.get("price_verification_status") or "").strip().lower()
    effective_from = (item.get("price_effective_from") or "").strip()
    try:
        amount = float(raw) if raw else None
    except ValueError:
        amount = None
    confirmed = bool(amount is not None and amount >= 0 and source and currency == "VND" and verification == "source_checked" and effective_from)
    return {"amount": amount, "currency": currency, "source": source, "verification": verification,
            "effective_from": effective_from, "effective_to": (item.get("price_effective_to") or "").strip(), "confirmed": confirmed}


class DemoEngine:
    """Content-Based recommender and train-only popularity fallback for the demo."""
    def __init__(self, root: Path | None = None):
        self.root = root or ROOT
        self.catalog = read_csv(self.root / "data/processed/tourism_catalog/items_v4.csv")
        overlay_path = self.root / "data/processed/tourism_catalog/metadata_overlay_v5.csv"
        self.metadata_overlay = read_csv(overlay_path) if overlay_path.exists() else []
        self.metadata_by_id = {row["item_id"]: row for row in self.metadata_overlay}
        hours_path = self.root / "data/processed/tourism_catalog/visit_hours.csv"
        hours = read_csv(hours_path) if hours_path.exists() else []
        self.visit_hours = {row["item_id"]: row for row in hours}
        self.sources = read_csv(self.root / "data/processed/tourism_catalog/item_sources_v4.csv")
        self.users = read_csv(self.root / "data/processed/synthetic_v2/users.csv")
        # The production demo ranking reads only the designated training split.
        self.training_split_path = self.root / "data/processed/modeling/train.csv"
        self.train_events = read_csv(self.training_split_path)
        self.item_index = {row["item_id"]: index for index, row in enumerate(self.catalog)}
        self.user_index = {row["user_id"]: index for index, row in enumerate(self.users)}
        self.user_by_id = {row["user_id"]: row for row in self.users}
        self.item_by_id = {row["item_id"]: row for row in self.catalog}
        self.features, self.vectorizer, self.encoder = build_item_features(
            self.catalog, self.sources, {"text_tfidf": 0.75, "categorical_one_hot": 0.5}
        )
        self.models = RecommenderSet(self.users, self.catalog, self.train_events, self.features,
                                     {"like": 1.0, "save": 1.5, "visit": 2.0})
        self.duration_metadata_count = sum(
            bool((self.metadata_by_id.get(row["item_id"], {}).get("duration_min") or "").strip()
                 or (self.metadata_by_id.get(row["item_id"], {}).get("duration_max") or "").strip())
            for row in self.catalog
        )
        self.positive_history: dict[str, set[int]] = {u: set() for u in self.user_index}
        for event in self.train_events:
            if event["event_type"] in POSITIVE:
                self.positive_history[event["user_id"]].add(self.item_index[event["item_id"]])
        self.all_history = self.models.seen_history
        self.provenance = {}
        aliases = {"keywords": "tags", "name_en": "name", "label": "name", "city_en": "province"}
        for row in self.sources:
            self.provenance.setdefault(row["item_id"], set()).update(
                aliases.get(value, value) for value in row.get("fields_supported", "").split("|") if value
            )

    @property
    def stats(self) -> dict[str, int]:
        return {"items": len(self.catalog), "users": len(self.users), "interactions": len(self.train_events)}

    def exclusions(self, user_id: str | None, protocol: str) -> set[int]:
        """Protocol A hides train-positive items; Protocol B hides any train-seen item."""
        if user_id is None:
            return set()
        if protocol == "A":
            return set(self.positive_history.get(user_id, set()))
        return set(self.all_history.get(user_id, set()))

    def _explicit_profile_scores(self, categories: list[str], region: str | None, province: str | None) -> np.ndarray | None:
        """Build a query from catalog feature rows matching declared user preferences."""
        selected = []
        for index, item in enumerate(self.catalog):
            supported = self.provenance.get(item["item_id"], set())
            category_match = not categories or ("category" in supported and item.get("category") in categories)
            region_match = not region or ("region" in supported and item.get("region") == region)
            province_match = not province or ("province" in supported and item.get("province") == province)
            if category_match and region_match and province_match and (categories or region or province):
                selected.append(index)
        if not selected:
            return None
        query = self.features[selected].mean(axis=0)
        query = normalize(np.asarray(query))
        return np.asarray(query @ self.features.T).ravel()

    def _candidate_filter(self, user_id: str | None, protocol: str, region: str | None,
                          province: str | None, categories: list[str], budget_max: float | None,
                          strict_budget: bool) -> tuple[list[int], dict[str, int]]:
        excluded = self.exclusions(user_id, protocol)
        counts = {"protocol_excluded": 0, "region_excluded": 0, "province_excluded": 0,
                  "category_excluded": 0, "over_budget_excluded": 0, "price_unknown_excluded": 0}
        kept = []
        for index, item in enumerate(self.catalog):
            if index in excluded:
                counts["protocol_excluded"] += 1; continue
            if region and item.get("region") != region:
                counts["region_excluded"] += 1; continue
            if province and item.get("province") != province:
                counts["province_excluded"] += 1; continue
            if categories and item.get("category") not in categories:
                counts["category_excluded"] += 1; continue
            if budget_max is not None:
                price = price_status(item, self.metadata_by_id.get(item["item_id"]))
                if price["confirmed"] and price["amount"] > budget_max:
                    counts["over_budget_excluded"] += 1; continue
                if strict_budget and not price["confirmed"]:
                    counts["price_unknown_excluded"] += 1; continue
            kept.append(index)
        return kept, counts

    def recommend(self, *, categories: list[str] | None = None, region: str | None = None,
                  province: str | None = None, budget_max: float | None = None,
                  strict_budget: bool = False, user_id: str | None = None,
                  protocol: str = "B", limit: int = 10, sort_by: str = "score",
                  visit_window: VisitWindow | None = None, include_unknown_hours: bool = False) -> dict[str, Any]:
        """Recommend from train-only history or explicit new-user profile."""
        categories = categories or []
        fallback = False; fallback_reason = ""
        if user_id:
            history = self.positive_history.get(user_id, set())
            if history:
                scores = self.models.scores(user_id, "content")
                method = "Content-Based"
            else:
                scores = self.models.popularity.copy(); method = "Popularity"
                fallback = True; fallback_reason = "Hồ sơ này chưa có lượt thích, lưu hoặc ghé thăm trong tập huấn luyện."
        else:
            explicit = self._explicit_profile_scores(categories, region, province)
            if explicit is not None:
                scores = explicit; method = "Content-Based (hồ sơ sở thích khai báo)"
            else:
                scores = self.models.popularity.copy(); method = "Popularity"
                fallback = True; fallback_reason = "Chưa đủ thông tin về loại hình du lịch hoặc khu vực bạn quan tâm."
        candidates, filter_counts = self._candidate_filter(user_id, protocol, region, province, categories, budget_max, strict_budget)
        time_matches = {}
        if visit_window is not None:
            filter_counts.update(time_no_fit=0, time_unknown_excluded=0)
            for index in candidates:
                hours = self.visit_hours.get(self.catalog[index]["item_id"])
                match = visit_window.match(hours)
                if match["status"] == "no_fit":
                    filter_counts["time_no_fit"] += 1
                elif match["status"] == "unknown" and not include_unknown_hours:
                    filter_counts["time_unknown_excluded"] += 1
                else:
                    time_matches[index] = match
            candidates = list(time_matches)
        scored = [(i, float(scores[i])) for i in candidates]
        if sort_by == "name":
            scored.sort(key=lambda x: ((self.catalog[x[0]].get("name") or "").casefold(), self.catalog[x[0]]["item_id"]))
        elif sort_by == "price":
            def price_order(row):
                item = self.catalog[row[0]]
                status = price_status(item, self.metadata_by_id.get(item["item_id"]))
                # Secondary-only and incomplete prices must not influence ordering.
                return (not status["confirmed"], status["amount"] if status["confirmed"] else float("inf"),
                        self.catalog[row[0]]["item_id"])
            scored.sort(key=price_order)
        else:
            scored.sort(key=lambda x: (-x[1], self.catalog[x[0]]["item_id"]))
        if visit_window is not None:
            scored.sort(key=lambda row: time_matches[row[0]]["status"] == "unknown")
        selected = scored[:max(1, min(int(limit), 50))]
        results = []
        liked_categories = set()
        if user_id:
            liked_categories = {self.catalog[i].get("category") for i in self.positive_history.get(user_id, set())}
        for rank, (index, score) in enumerate(selected, 1):
            item = self.catalog[index]
            reason = []
            if categories and item.get("category") in categories:
                reason.append("Thuộc loại hình du lịch bạn chọn")
            if region:
                reason.append("Thuộc vùng bạn chọn")
            if province:
                reason.append("Nằm trong tỉnh hoặc thành phố bạn chọn")
            if user_id and not fallback and item.get("category") in liked_categories:
                reason.append("Cùng loại hình với địa điểm từng được thích, lưu hoặc ghé thăm trong hồ sơ mô phỏng")
            if not reason and not fallback:
                reason.append("Có thông tin tương đồng với các địa điểm bạn quan tâm")
            if fallback:
                reason.append("Xếp hạng theo số lượt thích, lưu và ghé thăm trong tập huấn luyện")
            results.append({"rank": rank, "score": score, "item": item, "reason": reason,
                            "price": price_status(item, self.metadata_by_id.get(item["item_id"])),
                            "visit_time": time_matches.get(index)})
        duration_known = self.duration_metadata_count
        return {"results": results, "method": method, "fallback": fallback, "fallback_reason": fallback_reason,
                "candidate_count": len(candidates), "filter_counts": filter_counts,
                "duration_metadata_count": duration_known, "budget_max": budget_max,
                "strict_budget": strict_budget, "protocol": protocol, "sort_by": sort_by,
                "visit_window": visit_window}

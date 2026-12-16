"""Deterministic chronological partitioning for synthetic v2 events."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def parse_utc(value: str) -> datetime:
    """Parse an ISO timestamp and normalize it to UTC."""
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def temporal_split(events: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Split events at the approved 2026-07-01 and 2026-10-01 UTC cutoffs."""
    validation_start = datetime(2026, 7, 1, tzinfo=timezone.utc)
    test_start = datetime(2026, 10, 1, tzinfo=timezone.utc)
    result = {"train": [], "validation": [], "test": []}
    for event in events:
        timestamp = parse_utc(event["event_timestamp"])
        key = "train" if timestamp < validation_start else "validation" if timestamp < test_start else "test"
        result[key].append(event)
    for rows in result.values():
        rows.sort(key=lambda row: (parse_utc(row["event_timestamp"]), row["interaction_id"]))
    return result

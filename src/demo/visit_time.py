"""Match a requested visit against published regular opening hours."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta


@dataclass(frozen=True)
class VisitWindow:
    day: date
    start: time
    end: time
    minutes: int

    def __post_init__(self):
        if self.end <= self.start or self.minutes <= 0:
            raise ValueError("Cần chọn giờ kết thúc sau giờ bắt đầu và thời lượng lớn hơn 0.")

    def match(self, hours: dict[str, str] | None) -> dict[str, str]:
        if not hours:
            return {"status": "unknown"}
        source = {"source": hours["source_url"], "note": hours["note"]}
        if hours["effective_from"] and self.day < date.fromisoformat(hours["effective_from"]):
            return {"status": "unknown", **source}
        opening = time.fromisoformat(hours["opens"])
        closing = time.fromisoformat(hours["closes"])
        start = max(self.start, opening)
        finish = datetime.combine(self.day, start) + timedelta(minutes=self.minutes)
        last_entry = time.fromisoformat(hours["last_entry"]) if hours["last_entry"] else closing
        if (str(self.day.weekday()) not in hours["weekdays"].split("|")
                or start > last_entry
                or finish > datetime.combine(self.day, min(self.end, closing))):
            return {"status": "no_fit", **source}
        return {"status": "fits", "start": start.strftime("%H:%M"),
                "end": finish.strftime("%H:%M"), **source}

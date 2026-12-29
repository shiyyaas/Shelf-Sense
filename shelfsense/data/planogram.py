"""Planograms are the only permitted source of slot truth (decision D06)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .schema import validate

PLANOGRAM_SCHEMA = "planogram.schema.json"


@dataclass(frozen=True)
class Slot:
    slot_id: str
    row_id: str
    expected_sku: str
    capacity_facings: int
    polygon: tuple[tuple[float, float], ...]

    def bounds(self) -> tuple[float, float, float, float]:
        xs = [p[0] for p in self.polygon]
        ys = [p[1] for p in self.polygon]
        return min(xs), min(ys), max(xs), max(ys)

    def area(self) -> float:
        """Shoelace area in normalised units."""
        pts = self.polygon
        total = 0.0
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            total += x1 * y2 - x2 * y1
        return abs(total) / 2.0

    def contains(self, x: float, y: float) -> bool:
        """Ray casting; x and y are normalised coordinates."""
        inside = False
        pts = self.polygon
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 > y) != (y2 > y):
                x_cross = (x2 - x1) * (y - y1) / (y2 - y1) + x1
                if x < x_cross:
                    inside = not inside
        return inside


@dataclass(frozen=True)
class Planogram:
    planogram_id: str
    store_id: str
    bay_id: str
    valid_from: str
    rows: tuple[tuple[str, tuple[Slot, ...]], ...]
    valid_to: str = ""

    @classmethod
    def from_dict(cls, payload: dict) -> "Planogram":
        validate(payload, PLANOGRAM_SCHEMA)
        rows = []
        for row in payload["rows"]:
            slots = tuple(
                Slot(
                    slot_id=s["slot_id"],
                    row_id=row["row_id"],
                    expected_sku=s["expected_sku"],
                    capacity_facings=int(s["capacity_facings"]),
                    polygon=tuple((float(x), float(y)) for x, y in s["polygon"]),
                )
                for s in row["slots"]
            )
            rows.append((row["row_id"], slots))
        return cls(
            planogram_id=payload["planogram_id"],
            store_id=payload["store_id"],
            bay_id=payload["bay_id"],
            valid_from=payload["valid_from"],
            rows=tuple(rows),
            valid_to=payload.get("valid_to", ""),
        )

    @classmethod
    def from_file(cls, path: str | Path) -> "Planogram":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    def slots(self) -> tuple[Slot, ...]:
        return tuple(slot for _, row_slots in self.rows for slot in row_slots)

    def slot(self, slot_id: str) -> Slot:
        for candidate in self.slots():
            if candidate.slot_id == slot_id:
                return candidate
        raise KeyError(slot_id)

    def is_stale(self, observation_date: str, max_age_days: int) -> bool:
        """A layout older than `max_age_days` may not support a misplacement claim."""
        from datetime import date

        start = date.fromisoformat(self.valid_from)
        seen = date.fromisoformat(observation_date)
        return (seen - start).days > max_age_days

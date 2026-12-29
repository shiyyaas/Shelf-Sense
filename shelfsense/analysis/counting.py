"""Visible-facing counting with explicit observation states (R05 contract).

States are `measured`, `stale` and `not_assessable`. A blocked or unreadable frame
never produces a zero count: it produces `not_assessable` plus the last verified
counts marked stale. Inventory is never inferred from these numbers.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..infer.base import Detection

MEASURED = "measured"
STALE = "stale"
NOT_ASSESSABLE = "not_assessable"


@dataclass(frozen=True)
class CountingResult:
    state: str
    counts: dict[str, int]
    previous_counts: dict[str, int] = field(default_factory=dict)
    reasons: tuple[str, ...] = field(default_factory=tuple)

    @property
    def total(self) -> int:
        return sum(self.counts.values())

    def as_dict(self) -> dict:
        return {
            "state": self.state,
            "counts": dict(self.counts),
            "previous_counts": dict(self.previous_counts),
            "reasons": list(self.reasons),
        }


def count_by_label(detections: list[Detection], min_score: float = 0.3,
                   ignore_labels: tuple[str, ...] = ("unknown-product",)) -> dict[str, int]:
    """Count accepted detections per label, keeping unknown products separate."""
    counts: dict[str, int] = {}
    for detection in detections:
        if detection.score < min_score:
            continue
        if detection.label in ignore_labels:
            continue
        counts[detection.label] = counts.get(detection.label, 0) + 1
    return counts


def build_counting_result(
    detections: list[Detection],
    assessable: bool,
    reasons: tuple[str, ...] = (),
    previous: CountingResult | None = None,
    min_score: float = 0.3,
) -> CountingResult:
    if not assessable:
        return CountingResult(
            state=NOT_ASSESSABLE,
            counts={},
            previous_counts=dict(previous.counts) if previous and previous.state != NOT_ASSESSABLE else {},
            reasons=tuple(reasons) or ("not_assessable",),
        )
    return CountingResult(state=MEASURED, counts=count_by_label(detections, min_score), reasons=())

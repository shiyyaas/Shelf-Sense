"""Slot state machine against a planogram (R06 contract).

States: occupied, low, empty, misplaced, obstructed, not_assessable. Two rules
carry most of the weight: `empty` requires an assessable slot, and `misplaced` is
refused when the planogram may be stale, because a false "wrong product" claim
sends staff to fix nothing.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..data.planogram import Planogram, Slot
from ..infer.base import Detection
from .visibility import region_obstruction_fraction

OCCUPIED = "occupied"
LOW = "low"
EMPTY = "empty"
MISPLACED = "misplaced"
OBSTRUCTED = "obstructed"
NOT_ASSESSABLE = "not_assessable"
SLOT_STATES = (OCCUPIED, LOW, EMPTY, MISPLACED, OBSTRUCTED, NOT_ASSESSABLE)


@dataclass(frozen=True)
class SlotAnalysisConfig:
    min_score: float = 0.3
    obstruction_threshold: float = 0.5
    low_ratio: float = 0.5
    misplace_min_confidence: float = 0.6
    stale_planogram_days: int = 90
    observation_date: str = ""

    def stale(self, planogram: Planogram) -> bool:
        if not self.observation_date:
            return False
        return planogram.is_stale(self.observation_date, self.stale_planogram_days)


@dataclass(frozen=True)
class SlotResult:
    slot_id: str
    expected_sku: str
    state: str
    count: int
    detected_skus: dict[str, int] = field(default_factory=dict)
    confidence: float = 0.0
    reasons: tuple[str, ...] = field(default_factory=tuple)

    def as_dict(self) -> dict:
        return {
            "slot_id": self.slot_id,
            "expected_sku": self.expected_sku,
            "state": self.state,
            "count": self.count,
            "detected_skus": dict(self.detected_skus),
            "confidence": round(self.confidence, 4),
            "reasons": list(self.reasons),
        }


def _detections_in_slot(slot: Slot, detections: list[Detection], width: int, height: int) -> list[Detection]:
    inside: list[Detection] = []
    for detection in detections:
        cx, cy = detection.centre
        if slot.contains(cx / width, cy / height):
            inside.append(detection)
    return inside


def analyse_slot(
    slot: Slot,
    detections: list[Detection],
    image: np.ndarray,
    config: SlotAnalysisConfig,
    planogram_stale: bool = False,
) -> SlotResult:
    height, width = image.shape[:2]
    x1, y1, x2, y2 = slot.bounds()
    obstruction = region_obstruction_fraction(image, (x1, y1, x2, y2))
    if obstruction >= config.obstruction_threshold:
        return SlotResult(slot.slot_id, slot.expected_sku, OBSTRUCTED, 0, {}, 0.0,
                          (f"obstruction={obstruction:.2f}",))

    inside = [d for d in _detections_in_slot(slot, detections, width, height) if d.score >= config.min_score]
    if not inside:
        return SlotResult(slot.slot_id, slot.expected_sku, EMPTY, 0, {}, 0.0, ("no accepted facings",))

    counts: dict[str, int] = {}
    scores: dict[str, list[float]] = {}
    for detection in inside:
        counts[detection.label] = counts.get(detection.label, 0) + 1
        scores.setdefault(detection.label, []).append(detection.score)
    dominant = max(counts, key=lambda label: (counts[label], float(np.mean(scores[label]))))
    confidence = float(np.mean(scores[dominant]))
    total = sum(counts.values())

    if dominant != slot.expected_sku and confidence >= config.misplace_min_confidence:
        if planogram_stale:
            return SlotResult(slot.slot_id, slot.expected_sku, NOT_ASSESSABLE, total, counts, confidence,
                              ("layout may be stale",))
        return SlotResult(slot.slot_id, slot.expected_sku, MISPLACED, total, counts, confidence, ())

    if total >= slot.capacity_facings:
        return SlotResult(slot.slot_id, slot.expected_sku, OCCUPIED, total, counts, confidence, ())
    if total < max(1, int(np.ceil(slot.capacity_facings * config.low_ratio))):
        return SlotResult(slot.slot_id, slot.expected_sku, LOW, total, counts, confidence,
                          (f"below {config.low_ratio:.0%} of capacity {slot.capacity_facings}",))
    return SlotResult(slot.slot_id, slot.expected_sku, OCCUPIED, total, counts, confidence, ())


def analyse_slots(
    detections: list[Detection],
    planogram: Planogram,
    image: np.ndarray,
    config: SlotAnalysisConfig | None = None,
    frame_assessable: bool = True,
) -> dict[str, SlotResult]:
    config = config or SlotAnalysisConfig()
    results: dict[str, SlotResult] = {}
    if not frame_assessable:
        for slot in planogram.slots():
            results[slot.slot_id] = SlotResult(slot.slot_id, slot.expected_sku, NOT_ASSESSABLE, 0, {}, 0.0,
                                               ("frame not assessable",))
        return results
    stale = config.stale(planogram)
    for slot in planogram.slots():
        results[slot.slot_id] = analyse_slot(slot, detections, image, config, planogram_stale=stale)
    return results

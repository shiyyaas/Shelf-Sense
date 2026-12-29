"""R06 slot state machine: every state is reachable and none is invented."""

import numpy as np

from shelfsense.analysis.slots import (
    EMPTY,
    LOW,
    MISPLACED,
    NOT_ASSESSABLE,
    OCCUPIED,
    OBSTRUCTED,
    SlotAnalysisConfig,
    analyse_slots,
)
from shelfsense.data.planogram import Planogram
from shelfsense.infer.base import Detection

RED = (198, 38, 42)
BLUE = (34, 72, 196)
DARK = (52, 52, 58)


def make_image(dark_slot: bool = False) -> np.ndarray:
    image = np.full((100, 300, 3), 220, dtype=np.uint8)
    image[20:90, 10:90] = RED
    image[20:90, 110:190] = BLUE
    if dark_slot:
        image[0:100, 210:300] = DARK
    return image


def make_planogram(capacity: int = 1, valid_from: str = "2026-12-01") -> Planogram:
    slots = [
        {"slot_id": f"s{i}", "expected_sku": "sku-red", "capacity_facings": capacity,
         "polygon": [[i / 3, 0.0], [(i + 1) / 3, 0.0], [(i + 1) / 3, 1.0], [i / 3, 1.0]]}
        for i in range(3)
    ]
    return Planogram.from_dict({
        "planogram_id": "p1", "store_id": "s1", "bay_id": "b1",
        "valid_from": valid_from, "rows": [{"row_id": "r1", "slots": slots}],
    })


def test_occupied_misplaced_and_obstructed_in_one_frame():
    image = make_image(dark_slot=True)
    detections = [
        Detection((10, 20, 90, 90), 0.9, "sku-red"),
        Detection((110, 20, 190, 90), 0.9, "sku-blue"),
    ]
    results = analyse_slots(detections, make_planogram(), image)
    assert results["s0"].state == OCCUPIED
    assert results["s1"].state == MISPLACED
    assert results["s2"].state == OBSTRUCTED


def test_empty_requires_no_accepted_facings():
    image = make_image()
    results = analyse_slots([], make_planogram(), image)
    assert results["s0"].state == EMPTY
    assert results["s0"].count == 0


def test_low_when_below_ratio_of_capacity():
    image = make_image()
    detections = [Detection((10, 20, 90, 90), 0.9, "sku-red")]
    results = analyse_slots(detections, make_planogram(capacity=3), image)
    assert results["s0"].state == LOW


def test_stale_planogram_refuses_misplacement_claim():
    image = make_image()
    detections = [Detection((110, 20, 190, 90), 0.9, "sku-blue")]
    config = SlotAnalysisConfig(observation_date="2026-12-29", stale_planogram_days=30)
    results = analyse_slots(detections, make_planogram(valid_from="2020-01-01"), image, config=config)
    assert results["s1"].state == NOT_ASSESSABLE
    assert "stale" in " ".join(results["s1"].reasons)


def test_unassessable_frame_marks_every_slot_not_assessable():
    results = analyse_slots([], make_planogram(), make_image(), frame_assessable=False)
    assert {r.state for r in results.values()} == {NOT_ASSESSABLE}


def test_low_confidence_mismatch_is_not_called_misplaced():
    image = make_image()
    detections = [Detection((110, 20, 190, 90), 0.35, "sku-blue")]
    config = SlotAnalysisConfig(min_score=0.3, misplace_min_confidence=0.6)
    results = analyse_slots(detections, make_planogram(), image, config=config)
    assert results["s1"].state == OCCUPIED

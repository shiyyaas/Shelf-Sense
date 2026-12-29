"""One observation, end to end: detect, gate, count, analyse slots, record provenance.

Components stay independent: the detector knows nothing about planograms, the slot
analyser knows nothing about model licensing, and the observation records both so a
result can be audited or withdrawn later.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .analysis.counting import CountingResult, build_counting_result
from .analysis.slots import SlotAnalysisConfig, analyse_slots
from .analysis.visibility import assess_frame
from .data.planogram import Planogram
from .infer.base import Detector

SCHEMA_VERSION = "shelfsense.observation.v1"


@dataclass
class AnalysisConfig:
    min_score: float = 0.3
    max_detections_recorded: int = 500
    slot: SlotAnalysisConfig = field(default_factory=SlotAnalysisConfig)


def analyze_frame(
    image: np.ndarray,
    detector: Detector,
    planogram: Planogram,
    observation_id: str,
    observed_at: str,
    source: str = "synthetic",
    config: AnalysisConfig | None = None,
    previous: CountingResult | None = None,
) -> dict:
    """Produce an observation. `source` is `synthetic` or `store` and is never inferred."""
    config = config or AnalysisConfig()
    visibility = assess_frame(image)
    # The detector always runs so an overlay can show what it saw; counting and slot
    # states ignore its output when the frame is not assessable.
    detections = detector.predict(image)
    counting = build_counting_result(
        detections,
        assessable=visibility.assessable,
        reasons=visibility.reasons,
        previous=previous,
        min_score=config.min_score,
    )
    slots = analyse_slots(
        detections,
        planogram,
        image,
        config=SlotAnalysisConfig(
            min_score=config.min_score,
            obstruction_threshold=config.slot.obstruction_threshold,
            low_ratio=config.slot.low_ratio,
            misplace_min_confidence=config.slot.misplace_min_confidence,
            stale_planogram_days=config.slot.stale_planogram_days,
            observation_date=observed_at,
        ),
        frame_assessable=visibility.assessable,
    )
    kept = [d for d in detections if d.score >= config.min_score][: config.max_detections_recorded]
    return {
        "schema_version": SCHEMA_VERSION,
        "observation_id": observation_id,
        "observed_at": observed_at,
        "source": source,
        "data_label": "synthetic" if source == "synthetic" else "store-capture",
        "model": detector.info.describe(),
        "planogram": {
            "planogram_id": planogram.planogram_id,
            "bay_id": planogram.bay_id,
            "valid_from": planogram.valid_from,
        },
        "frame": {
            "assessable": visibility.assessable,
            "sharpness": visibility.sharpness,
            "clipped_fraction": visibility.clipped_fraction,
            "obstructed_fraction": visibility.obstructed_fraction,
            "reasons": list(visibility.reasons),
            "width": int(image.shape[1]),
            "height": int(image.shape[0]),
        },
        "counting": counting.as_dict(),
        "slots": {slot_id: result.as_dict() for slot_id, result in slots.items()},
        "detections": [
            {"box": [round(v, 2) for v in d.box], "score": round(d.score, 4), "label": d.label}
            for d in kept
        ],
    }


def summarize_states(observation: dict) -> dict[str, int]:
    counts: dict[str, int] = {}
    for result in observation["slots"].values():
        counts[result["state"]] = counts.get(result["state"], 0) + 1
    return counts

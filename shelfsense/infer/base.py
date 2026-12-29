"""Common detector interface: boxes out, provenance attached."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, Sequence

import numpy as np

Box = tuple[float, float, float, float]


@dataclass(frozen=True)
class Detection:
    box: Box  # absolute pixels, x1 y1 x2 y2
    score: float
    label: str

    @property
    def centre(self) -> tuple[float, float]:
        x1, y1, x2, y2 = self.box
        return (x1 + x2) / 2.0, (y1 + y2) / 2.0

    @property
    def area(self) -> float:
        x1, y1, x2, y2 = self.box
        return max(0.0, x2 - x1) * max(0.0, y2 - y1)


@dataclass(frozen=True)
class DetectorInfo:
    name: str
    version: str
    licence: str
    weights_origin: str
    input_size: int
    commercial_use: bool = False
    notes: tuple[str, ...] = field(default_factory=tuple)

    def describe(self) -> dict[str, object]:
        return {
            "name": self.name,
            "version": self.version,
            "licence": self.licence,
            "weights_origin": self.weights_origin,
            "input_size": self.input_size,
            "commercial_use": self.commercial_use,
            "notes": list(self.notes),
        }


class Detector(Protocol):
    info: DetectorInfo

    def predict(self, image: np.ndarray) -> list[Detection]:
        """Return detections for an HxWx3 uint8 RGB image."""
        ...


def filter_detections(detections: Sequence[Detection], min_score: float) -> list[Detection]:
    """Keep detections at or above the operating threshold, best first."""
    kept = [d for d in detections if d.score >= min_score]
    return sorted(kept, key=lambda d: d.score, reverse=True)

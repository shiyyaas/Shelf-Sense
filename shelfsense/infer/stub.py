"""Degenerate detectors so every metric has a floor (PLAN 6.1)."""

from __future__ import annotations

import numpy as np

from .base import Detection, DetectorInfo


class EmptyDetector:
    """Predicts nothing.

    A model that cannot beat this on the same test data has produced no signal.
    """

    info = DetectorInfo(
        name="empty",
        version="1",
        licence="n/a (no model)",
        weights_origin="none",
        input_size=0,
        commercial_use=True,
        notes=("degenerate baseline",),
    )

    def predict(self, image: np.ndarray) -> list[Detection]:
        return []

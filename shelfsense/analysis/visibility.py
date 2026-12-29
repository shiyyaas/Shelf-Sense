"""Visibility gate: decides whether a frame or region may be assessed at all.

The gate only looks at image evidence (sharpness, clipping, dark occluder
coverage). It deliberately never uses detection counts, because "we found no
boxes" is exactly the reasoning that turns a blocked view into an out-of-stock
claim (PLAN 5.1, R06 5.2).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

DARK_VALUE = 0.35
LOW_SATURATION = 0.25


@dataclass(frozen=True)
class FrameVisibility:
    assessable: bool
    sharpness: float
    clipped_fraction: float
    obstructed_fraction: float
    reasons: tuple[str, ...] = field(default_factory=tuple)


def laplacian_variance(gray: np.ndarray) -> float:
    """Focus measure. Larger is sharper; a flat frame scores near zero."""
    g = gray.astype(np.float32)
    laplacian = (
        -4.0 * g[1:-1, 1:-1]
        + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    )
    return float(laplacian.var())


def _saturation_value(image: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    rgb = image.astype(np.float32) / 255.0
    maxc = rgb.max(axis=-1)
    minc = rgb.min(axis=-1)
    sat = np.where(maxc > 0, (maxc - minc) / np.maximum(maxc, 1e-6), 0.0)
    return sat, maxc


def assess_frame(
    image: np.ndarray,
    min_sharpness: float = 12.0,
    max_clipped: float = 0.35,
    max_obstructed: float = 0.45,
) -> FrameVisibility:
    gray = image.astype(np.float32) @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    sharpness = laplacian_variance(gray)
    clipped = float(((gray <= 6) | (gray >= 249)).mean())
    sat, val = _saturation_value(image)
    obstructed = float(((val < DARK_VALUE) & (sat < LOW_SATURATION)).mean())
    reasons: list[str] = []
    if sharpness < min_sharpness:
        reasons.append("blurred")
    if clipped > max_clipped:
        reasons.append("exposure_clipped")
    if obstructed > max_obstructed:
        reasons.append("occluded")
    return FrameVisibility(
        assessable=not reasons,
        sharpness=round(sharpness, 3),
        clipped_fraction=round(clipped, 4),
        obstructed_fraction=round(obstructed, 4),
        reasons=tuple(reasons),
    )


def region_obstruction_fraction(image: np.ndarray, bbox: tuple[float, float, float, float]) -> float:
    """Dark, unsaturated coverage inside a normalised bbox.

    A real store needs a trained occluder model; this measures the geometric case
    where a carton, shutter or body blocks the slot. Recorded as a limitation.
    """
    height, width = image.shape[:2]
    x1, y1, x2, y2 = bbox
    xs, xe = int(max(0, x1 * width)), int(min(width, x2 * width))
    ys, ye = int(max(0, y1 * height)), int(min(height, y2 * height))
    if xe <= xs or ye <= ys:
        return 0.0
    patch = image[ys:ye, xs:xe]
    sat, val = _saturation_value(patch)
    return float(((val < DARK_VALUE) & (sat < LOW_SATURATION)).mean())

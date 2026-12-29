"""Saturated-component baseline used to validate the pipeline, not to detect products.

This adapter exists so counting and slot logic can be exercised end to end with
exact synthetic ground truth. It segments saturated pixels, labels connected
components and assigns the nearest palette colour. It is a controlled baseline:
it has no notion of packaging, branding or occlusion, and must never be
reported as a product detector.
"""

from __future__ import annotations

import numpy as np

from .base import Detection, DetectorInfo


def rgb_to_hsv(image: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rgb = image.astype(np.float32) / 255.0
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    maxc = rgb.max(axis=-1)
    minc = rgb.min(axis=-1)
    delta = maxc - minc
    sat = np.where(maxc > 0, delta / np.maximum(maxc, 1e-6), 0.0)
    return np.zeros_like(maxc), sat, maxc


def label_components(mask: np.ndarray, max_iterations: int = 512) -> np.ndarray:
    """8-connected component labelling by iterative minimum propagation.

    Vectorised so it needs only numpy. Convergence is bounded by blob diameter in
    pixels, which is small after the caller downsamples.
    """
    rows, cols = mask.shape
    labels = np.where(mask, np.arange(rows * cols).reshape(rows, cols), -1).astype(np.int64)
    for _ in range(max_iterations):
        previous = labels
        padded = np.pad(labels, 1, constant_values=-1)
        neigh = [padded[:-2, 1:-1], padded[2:, 1:-1], padded[1:-1, :-2], padded[1:-1, 2:],
                 padded[:-2, :-2], padded[:-2, 2:], padded[2:, :-2], padded[2:, 2:]]
        raised = np.full_like(labels, np.iinfo(np.int64).max)
        for n in neigh:
            raised = np.where(n >= 0, np.minimum(raised, n), raised)
        labels = np.where(mask, np.minimum(labels, raised), -1)
        if np.array_equal(labels, previous):
            break
    return labels


class ColourBlobDetector:
    info = DetectorInfo(
        name="colour-blob-baseline",
        version="1",
        licence="project code (no third-party model)",
        weights_origin="none (no pretrained weights)",
        input_size=0,
        commercial_use=True,
        notes=(
            "controlled baseline for pipeline validation",
            "not a product detector",
        ),
    )

    def __init__(
        self,
        palette: dict[str, tuple[int, int, int]],
        min_saturation: float = 0.35,
        min_area_fraction: float = 0.0006,
        downscale: int = 2,
        colour_tolerance: float = 70.0,
    ) -> None:
        self.palette = {k: np.array(v, dtype=np.float32) for k, v in palette.items()}
        self.min_saturation = min_saturation
        self.min_area_fraction = min_area_fraction
        self.downscale = downscale
        self.colour_tolerance = colour_tolerance

    def predict(self, image: np.ndarray) -> list[Detection]:
        height, width = image.shape[:2]
        step = self.downscale
        small = image[::step, ::step]
        _, sat, val = rgb_to_hsv(small)
        mask = (sat >= self.min_saturation) & (val >= 0.15)
        if not mask.any():
            return []
        labels = label_components(mask)
        flat = labels.ravel()
        valid = flat >= 0
        ids, counts = np.unique(flat[valid], return_counts=True)
        min_pixels = self.min_area_fraction * labels.size
        detections: list[Detection] = []
        for component, count in zip(ids, counts):
            if count < min_pixels:
                continue
            ys, xs = np.nonzero(labels == component)
            mean_rgb = small[ys, xs].reshape(-1, 3).mean(axis=0)
            label, distance = self._nearest(mean_rgb)
            if label is None:
                continue
            score = float(np.clip(1.0 - distance / (self.colour_tolerance * 2.0), 0.05, 0.99))
            detections.append(
                Detection(
                    box=(
                        float(xs.min() * step),
                        float(ys.min() * step),
                        float((xs.max() + 1) * step),
                        float((ys.max() + 1) * step),
                    ),
                    score=score,
                    label=label,
                )
            )
        detections.sort(key=lambda d: d.score, reverse=True)
        return detections

    def _nearest(self, rgb: np.ndarray) -> tuple[str | None, float]:
        best_label, best_distance = None, float("inf")
        for label, reference in self.palette.items():
            distance = float(np.linalg.norm(rgb - reference))
            if distance < best_distance:
                best_label, best_distance = label, distance
        if best_distance > self.colour_tolerance:
            return None, best_distance
        return best_label, best_distance

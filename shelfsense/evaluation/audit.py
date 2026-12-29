"""Metrics that stay valid when an image is not fully annotated.

R22 has to compare models on the CC-BY-4.0 pack, which labels a fixed 60 products per
image and leaves the rest unlabelled. Precision and AP are undefined there: an unmatched
prediction may be a real product the annotator skipped. These metrics are different:

- `duplicate_rate` counts how many predictions land on the *same* labelled product. It
  needs no exhaustive labels, and it separates "fires twice on one product" from
  "fires on an unlabelled product", which the raw prediction-to-label ratio conflates.
- `saturation` records how often a model hits its own detection cap, which otherwise
  silently truncates counts on dense shelves.
- `recall_by_size` reports recall per product-size bucket so that a model that only
  finds large products cannot hide behind an aggregate number.
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np

from shelfsense.evaluation.detection import GroundTruth, box_iou
from shelfsense.infer.base import Detection

SIZE_BUCKETS = (
    ("tiny", 0.0, 0.0005),
    ("small", 0.0005, 0.002),
    ("medium", 0.002, 0.01),
    ("large", 0.01, 1.01),
)


def duplicate_rate(predictions: list[Detection], truths: list[GroundTruth],
                   score_threshold: float = 0.3, iou_threshold: float = 0.5) -> dict:
    """Predictions per matched product. 1.0 means no product is detected twice."""
    per_product: list[int] = []
    for truth in truths:
        hits = sum(1 for pred in predictions
                   if pred.score >= score_threshold and box_iou(pred.box, truth.box) >= iou_threshold)
        if hits:
            per_product.append(hits)
    if not per_product:
        return {"matched_products": 0, "mean_predictions_per_matched": float("nan"), "duplicate_rate": float("nan")}
    total = sum(per_product)
    return {
        "matched_products": len(per_product),
        "mean_predictions_per_matched": round(total / len(per_product), 3),
        "duplicate_rate": round((total - len(per_product)) / total, 3),
        "products_with_duplicates": sum(1 for count in per_product if count > 1),
    }


def recall_by_size(predictions: list[Detection], truths: list[GroundTruth], image_area: float,
                   score_threshold: float = 0.3, iou_threshold: float = 0.5) -> dict:
    """Fraction of labelled products found, split by the product's share of the image."""
    totals: dict[str, int] = defaultdict(int)
    found: dict[str, int] = defaultdict(int)
    for truth in truths:
        x0, y0, x1, y1 = truth.box
        share = max(0.0, (x1 - x0)) * max(0.0, (y1 - y0)) / max(image_area, 1.0)
        for name, low, high in SIZE_BUCKETS:
            if low <= share < high:
                totals[name] += 1
                if any(pred.score >= score_threshold and box_iou(pred.box, truth.box) >= iou_threshold
                       for pred in predictions):
                    found[name] += 1
                break
    return {
        name: {"labelled": totals[name], "found": found[name],
               "recall": round(found[name] / totals[name], 3) if totals[name] else None}
        for name, _, _ in SIZE_BUCKETS if totals[name]
    }


def saturation(detections_per_image: list[int], cap: int) -> dict:
    """How often a model returned exactly its maximum number of detections."""
    at_cap = sum(1 for count in detections_per_image if count >= cap)
    return {
        "cap": cap,
        "images_at_cap": at_cap,
        "images": len(detections_per_image),
        "fraction_at_cap": round(at_cap / max(len(detections_per_image), 1), 3),
    }


def annotation_audit(truths: list[GroundTruth], image_area: float) -> dict:
    """Quantify how much of an image the annotations actually cover.

    Used to decide whether precision and AP may be reported at all. A set that labels a
    small share of the shelf area cannot support them.
    """
    if not truths:
        return {"labelled_products": 0, "labelled_area_fraction": 0.0}
    areas = []
    for truth in truths:
        x0, y0, x1, y1 = truth.box
        areas.append(max(0.0, x1 - x0) * max(0.0, y1 - y0))
    covered = float(np.clip(np.sum(areas), 0, image_area))
    return {
        "labelled_products": len(truths),
        "labelled_area_fraction": round(covered / max(image_area, 1.0), 4),
        "median_product_area_px": round(float(np.median(areas)), 1),
    }


def prediction_self_consistency(predictions: list[Detection], image_area: float,
                                score_threshold: float = 0.3, iou_threshold: float = 0.5,
                                grid: int = 256) -> dict:
    """Are a model's boxes distinct objects, or the same object counted repeatedly?

    Independent of any annotation: counts how many predicted boxes overlap another
    predicted box, and how much of the image the union of boxes covers. A model that
    fires several times per product shows a high overlap share; one that tiles a dense
    shelf with distinct products shows a low overlap share and high coverage.
    """
    kept = [p for p in predictions if p.score >= score_threshold]
    if not kept:
        return {"boxes": 0, "overlapping_fraction": float("nan"), "union_coverage": 0.0}
    boxes = np.array([p.box for p in kept], dtype=float)
    overlapping = 0
    for index in range(len(boxes)):
        others = np.delete(boxes, index, axis=0)
        x1 = np.maximum(boxes[index][0], others[:, 0])
        y1 = np.maximum(boxes[index][1], others[:, 1])
        x2 = np.minimum(boxes[index][2], others[:, 2])
        y2 = np.minimum(boxes[index][3], others[:, 3])
        inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
        area = (boxes[index][2] - boxes[index][0]) * (boxes[index][3] - boxes[index][1])
        other_areas = (others[:, 2] - others[:, 0]) * (others[:, 3] - others[:, 1])
        union = area + other_areas - inter
        if float(np.max(np.where(union > 0, inter / np.maximum(union, 1e-9), 0.0))) >= iou_threshold:
            overlapping += 1

    # Rasterise to a coarse grid: exact union area is O(n^2) and unnecessary here.
    mask = np.zeros((grid, grid), dtype=bool)
    scale = grid / max(float(np.sqrt(image_area)), 1.0)
    for box in boxes:
        x0, y0, x1, y1 = box
        mask[max(0, int(y0 * scale)):min(grid, int(np.ceil(y1 * scale))),
             max(0, int(x0 * scale)):min(grid, int(np.ceil(x1 * scale)))] = True
    return {
        "boxes": len(kept),
        "overlapping_fraction": round(overlapping / len(kept), 3),
        "union_coverage": round(float(mask.mean()), 3),
    }

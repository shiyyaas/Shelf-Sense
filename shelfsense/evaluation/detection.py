"""Detection evaluation: COCO-style 101-point AP, one-to-one IoU matching.

Conventions are pinned here so results stay comparable between runs: greedy
per-image matching by descending score, highest-IoU assignment, 101 recall points,
IoU sweep 0.50:0.05:0.95. Any change to these defaults invalidates comparisons
with earlier ShelfSense runs and must be recorded in experiments.csv.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..infer.base import Detection

IOU_THRESHOLDS = tuple(round(0.5 + 0.05 * i, 2) for i in range(10))
RECALL_POINTS = np.linspace(0.0, 1.0, 101)


def box_iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


@dataclass
class GroundTruth:
    box: tuple[float, float, float, float]
    label: str


def match_image(
    predictions: list[Detection], truths: list[GroundTruth], iou_threshold: float
) -> tuple[np.ndarray, int]:
    """Greedy one-to-one matching. Returns a TP mask aligned with predictions and GT count."""
    matched = np.zeros(len(truths), dtype=bool)
    tp = np.zeros(len(predictions), dtype=bool)
    order = np.argsort([-p.score for p in predictions]) if predictions else np.array([], dtype=int)
    for index in order:
        prediction = predictions[index]
        best_iou, best_gt = iou_threshold, -1
        for gt_index, truth in enumerate(truths):
            if matched[gt_index] or truth.label != prediction.label:
                continue
            iou = box_iou(prediction.box, truth.box)
            if iou >= best_iou:
                best_iou, best_gt = iou, gt_index
        if best_gt >= 0:
            matched[best_gt] = True
            tp[index] = True
    return tp, len(truths)


def average_precision(tp: np.ndarray, scores: np.ndarray, n_truth: int) -> float:
    if n_truth == 0:
        return float("nan")
    tp = np.asarray(tp, dtype=bool)
    scores = np.asarray(scores, dtype=float)
    order = np.argsort(-scores)
    tp = tp[order]
    scores = scores[order]
    tp_cum = np.cumsum(tp)
    fp_cum = np.cumsum(~tp)
    recall = tp_cum / n_truth
    precision = tp_cum / np.maximum(tp_cum + fp_cum, 1e-9)
    # Make precision monotonically decreasing, as in the standard interpolated AP.
    for i in range(len(precision) - 2, -1, -1):
        precision[i] = max(precision[i], precision[i + 1])
    ap = 0.0
    for point in RECALL_POINTS:
        candidates = precision[recall >= point]
        ap += float(candidates.max()) if candidates.size else 0.0
    return ap / len(RECALL_POINTS)


def evaluate_detection(
    predictions: dict[str, list[Detection]],
    ground_truth: dict[str, list[GroundTruth]],
    classes: tuple[str, ...] | None = None,
    score_threshold: float = 0.3,
    iou_thresholds: tuple[float, ...] = IOU_THRESHOLDS,
    primary_iou: float = 0.5,
) -> dict:
    image_ids = sorted(set(predictions) | set(ground_truth))
    labels = classes or tuple(sorted({g.label for gts in ground_truth.values() for g in gts}))
    ap_by_iou: dict[float, dict[str, float]] = {}
    for threshold in iou_thresholds:
        per_class: dict[str, float] = {}
        for label in labels:
            tp_all, score_all, n_truth = [], [], 0
            for image_id in image_ids:
                preds = [p for p in predictions.get(image_id, [])
                         if p.score >= score_threshold and p.label == label]
                gts = [g for g in ground_truth.get(image_id, []) if g.label == label]
                tp, count = match_image(preds, gts, threshold)
                tp_all.extend(tp.tolist())
                score_all.extend([p.score for p in preds])
                n_truth += count
            if n_truth == 0:
                continue
            per_class[label] = average_precision(np.array(tp_all, dtype=bool), np.array(score_all, dtype=float), n_truth)
        ap_by_iou[threshold] = per_class

    def mean_over(values: list[float]) -> float:
        clean = [v for v in values if not np.isnan(v)]
        return float(np.mean(clean)) if clean else float("nan")

    map50 = mean_over(list(ap_by_iou.get(primary_iou, {}).values()))
    map50_95 = mean_over([v for per_class in ap_by_iou.values() for v in per_class.values()])

    tp_total = fp_total = fn_total = 0
    per_class_counts: dict[str, dict[str, int]] = {}
    for label in labels:
        class_tp = class_fp = class_fn = 0
        for image_id in image_ids:
            preds = [p for p in predictions.get(image_id, []) if p.score >= score_threshold and p.label == label]
            gts = [g for g in ground_truth.get(image_id, []) if g.label == label]
            tp, n_truth = match_image(preds, gts, primary_iou)
            class_tp += int(tp.sum())
            class_fp += int((~tp).sum())
            class_fn += n_truth - int(tp.sum())
        per_class_counts[label] = {"tp": class_tp, "fp": class_fp, "fn": class_fn}
        tp_total += class_tp
        fp_total += class_fp
        fn_total += class_fn

    precision = tp_total / max(tp_total + fp_total, 1)
    recall = tp_total / max(tp_total + fn_total, 1)
    f1 = 2 * precision * recall / max(precision + recall, 1e-9)
    class_f1 = []
    for counts in per_class_counts.values():
        p = counts["tp"] / max(counts["tp"] + counts["fp"], 1)
        r = counts["tp"] / max(counts["tp"] + counts["fn"], 1)
        class_f1.append(2 * p * r / max(p + r, 1e-9))

    return {
        "mAP50": round(map50, 4),
        "mAP50_95": round(map50_95, 4),
        "precision_at_threshold": round(precision, 4),
        "recall_at_threshold": round(recall, 4),
        "micro_f1": round(f1, 4),
        "macro_f1": round(float(np.mean(class_f1)) if class_f1 else float("nan"), 4),
        "ap_per_class_iou50": {k: round(v, 4) for k, v in ap_by_iou.get(primary_iou, {}).items()},
        "counts": per_class_counts,
        "totals": {"tp": tp_total, "fp": fp_total, "fn": fn_total, "images": len(image_ids)},
        "conventions": {
            "iou_sweep": list(iou_thresholds),
            "recall_points": 101,
            "score_threshold": score_threshold,
            "matching": "greedy one-to-one, highest IoU",
        },
    }

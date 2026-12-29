"""Visible-count error metrics (PLAN 7). Truth and prediction use identical units."""

from __future__ import annotations

import numpy as np


def count_metrics(truth: dict[str, dict[str, int]], predicted: dict[str, dict[str, int]]) -> dict:
    """Per-image, per-SKU absolute differences; zero-count cases reported apart."""
    keys = sorted(set(truth) | set(predicted))
    diffs: list[float] = []
    signed: list[float] = []
    zero_truth_errors: list[float] = []
    total_truth = 0.0
    total_abs = 0.0
    per_sku: dict[str, list[float]] = {}
    for image_id in keys:
        true_counts = truth.get(image_id, {})
        pred_counts = predicted.get(image_id, {})
        for sku in sorted(set(true_counts) | set(pred_counts)):
            t = float(true_counts.get(sku, 0))
            p = float(pred_counts.get(sku, 0))
            diff = p - t
            diffs.append(abs(diff))
            signed.append(diff)
            total_truth += t
            total_abs += abs(diff)
            per_sku.setdefault(sku, []).append(abs(diff))
            if t == 0:
                zero_truth_errors.append(abs(diff))
    if not diffs:
        return {"mae": float("nan"), "n_pairs": 0}
    arrays = np.array(diffs, dtype=float)
    return {
        "mae": round(float(arrays.mean()), 4),
        "bias": round(float(np.mean(signed)), 4),
        "rmse": round(float(np.sqrt(np.mean(np.square(signed)))), 4),
        "wape": round(float(total_abs / total_truth), 4) if total_truth > 0 else float("nan"),
        "median_abs_error": round(float(np.median(arrays)), 4),
        "max_abs_error": round(float(arrays.max()), 4),
        "zero_truth_pairs": len(zero_truth_errors),
        "zero_truth_mean_abs_error": round(float(np.mean(zero_truth_errors)), 4) if zero_truth_errors else 0.0,
        "n_pairs": len(diffs),
        "per_sku_mae": {sku: round(float(np.mean(v)), 4) for sku, v in sorted(per_sku.items())},
    }

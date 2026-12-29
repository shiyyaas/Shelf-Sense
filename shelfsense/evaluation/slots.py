"""Slot-state metrics with the degenerate baselines that give them meaning."""

from __future__ import annotations

import numpy as np

from ..analysis.slots import EMPTY, OCCUPIED, SLOT_STATES


def confusion(truth: dict[str, str], predicted: dict[str, str]) -> dict[str, dict[str, int]]:
    matrix = {actual: {pred: 0 for pred in SLOT_STATES} for actual in SLOT_STATES}
    for slot_id, actual in truth.items():
        guess = predicted.get(slot_id, "missing")
        if actual in matrix and guess in matrix[actual]:
            matrix[actual][guess] += 1
    return matrix


def slot_metrics(truth: dict[str, str], predicted: dict[str, str]) -> dict:
    matrix = confusion(truth, predicted)
    per_state: dict[str, dict[str, float]] = {}
    f1s = []
    for state in SLOT_STATES:
        tp = matrix[state][state]
        fn = sum(matrix[state].values()) - tp
        fp = sum(matrix[other][state] for other in SLOT_STATES if other != state)
        precision = tp / max(tp + fp, 1e-9) if (tp + fp) else float("nan")
        recall = tp / max(tp + fn, 1e-9) if (tp + fn) else float("nan")
        f1 = (2 * precision * recall / (precision + recall)) if (precision and recall and not np.isnan(precision)
                                                               and not np.isnan(recall)) else float("nan")
        per_state[state] = {
            "support": tp + fn,
            "precision": round(float(precision), 4) if not np.isnan(precision) else None,
            "recall": round(float(recall), 4) if not np.isnan(recall) else None,
            "f1": round(float(f1), 4) if not np.isnan(f1) else None,
        }
        if per_state[state]["f1"] is not None:
            f1s.append(per_state[state]["f1"])
    accuracy = sum(matrix[s][s] for s in SLOT_STATES) / max(len(truth), 1)
    return {
        "accuracy": round(accuracy, 4),
        "macro_f1": round(float(np.mean(f1s)), 4) if f1s else float("nan"),
        "per_state": per_state,
        "confusion": matrix,
        "n_slots": len(truth),
    }


def baseline_metrics(truth: dict[str, str], state: str = OCCUPIED) -> dict:
    """Score a system that always predicts one state; the floor any model must beat."""
    return slot_metrics(truth, {slot_id: state for slot_id in truth})


def binary_metrics(truth: dict[str, str], predicted: dict[str, str], positive: str) -> dict[str, float]:
    tp = sum(1 for k, v in truth.items() if v == positive and predicted.get(k) == positive)
    fp = sum(1 for k, v in truth.items() if v != positive and predicted.get(k) == positive)
    fn = sum(1 for k, v in truth.items() if v == positive and predicted.get(k) != positive)
    precision = tp / max(tp + fp, 1e-9) if (tp + fp) else float("nan")
    recall = tp / max(tp + fn, 1e-9) if (tp + fn) else float("nan")
    f1 = (2 * precision * recall / (precision + recall)) if (tp and precision and recall) else 0.0
    return {
        "positive": positive,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(float(precision), 4) if not np.isnan(precision) else float("nan"),
        "recall": round(float(recall), 4) if not np.isnan(recall) else float("nan"),
        "f1": round(float(f1), 4),
    }

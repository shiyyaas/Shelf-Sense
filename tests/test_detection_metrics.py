"""Metric correctness: every expectation here is computed by hand."""

import pytest

from shelfsense.evaluation.detection import GroundTruth, average_precision, box_iou, evaluate_detection
from shelfsense.infer.base import Detection


def test_box_iou_basic():
    assert box_iou((0, 0, 10, 10), (0, 0, 10, 10)) == pytest.approx(1.0)
    assert box_iou((0, 0, 10, 10), (10, 10, 20, 20)) == 0.0
    assert box_iou((0, 0, 10, 10), (0, 0, 5, 10)) == pytest.approx(0.5)


def test_average_precision_matches_hand_computation():
    # Two GT, one TP at high score, one FP at lower score: 51 of 101 recall points reach precision 1.
    tp = [True, False]
    scores = [0.9, 0.4]
    assert average_precision(tp, scores, 2) == pytest.approx(51 / 101, abs=1e-6)


def test_perfect_predictions_score_one():
    preds = {"i": [Detection((0, 0, 10, 10), 0.9, "a"), Detection((100, 100, 110, 110), 0.8, "a")]}
    gts = {"i": [GroundTruth((0, 0, 10, 10), "a"), GroundTruth((100, 100, 110, 110), "a")]}
    result = evaluate_detection(preds, gts, classes=("a",))
    assert result["mAP50"] == pytest.approx(1.0)
    assert result["micro_f1"] == pytest.approx(1.0)


def test_other_class_predictions_do_not_lower_a_class_ap():
    preds = {"i": [Detection((0, 0, 10, 10), 0.9, "a"), Detection((200, 200, 210, 210), 0.95, "b")]}
    gts = {"i": [GroundTruth((0, 0, 10, 10), "a")]}
    result = evaluate_detection(preds, gts, classes=("a",))
    assert result["mAP50"] == pytest.approx(1.0)


def test_map50_95_never_exceeds_map50():
    preds = {"i": [Detection((0, 0, 10, 10), 0.9, "a")]}
    gts = {"i": [GroundTruth((0, 0, 10, 10), "a")]}
    result = evaluate_detection(preds, gts, classes=("a",))
    assert result["mAP50_95"] <= result["mAP50"]


def test_empty_predictions_report_zero_recall_not_crash():
    result = evaluate_detection({"i": []}, {"i": [GroundTruth((0, 0, 5, 5), "a")]}, classes=("a",))
    assert result["mAP50"] == 0.0
    assert result["recall_at_threshold"] == 0.0
    assert result["totals"]["fn"] == 1

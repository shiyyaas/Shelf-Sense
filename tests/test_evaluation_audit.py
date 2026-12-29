"""Tests for the metrics that R22 relies on when labels are incomplete."""

from __future__ import annotations

import pytest

from shelfsense.evaluation.audit import (
    annotation_audit,
    duplicate_rate,
    recall_by_size,
    saturation,
)
from shelfsense.evaluation.detection import GroundTruth
from shelfsense.infer.base import Detection


def product(box, score=0.9):
    return Detection(tuple(float(v) for v in box), score, "product")


def test_duplicate_rate_counts_two_boxes_on_one_product():
    truth = [GroundTruth((0.0, 0.0, 10.0, 10.0), "product")]
    preds = [product((0, 0, 10, 10)), product((0.5, 0.5, 10.5, 10.5))]
    result = duplicate_rate(preds, truth)
    assert result["matched_products"] == 1
    assert result["mean_predictions_per_matched"] == 2.0
    assert result["duplicate_rate"] == 0.5


def test_duplicate_rate_ignores_predictions_on_unlabelled_products():
    """The whole point: an extra box away from any label is not a duplicate."""
    truth = [GroundTruth((0.0, 0.0, 10.0, 10.0), "product")]
    preds = [product((0, 0, 10, 10)), product((50, 50, 60, 60))]
    result = duplicate_rate(preds, truth)
    assert result["mean_predictions_per_matched"] == 1.0
    assert result["duplicate_rate"] == 0.0


def test_duplicate_rate_respects_score_threshold():
    truth = [GroundTruth((0.0, 0.0, 10.0, 10.0), "product")]
    preds = [product((0, 0, 10, 10), score=0.9), product((0, 0, 10, 10), score=0.1)]
    assert duplicate_rate(preds, truth, score_threshold=0.3)["duplicate_rate"] == 0.0
    assert duplicate_rate(preds, truth, score_threshold=0.05)["duplicate_rate"] == 0.5


def test_recall_by_size_buckets_by_share_of_image():
    truths = [
        GroundTruth((0.0, 0.0, 20.0, 20.0), "product"),        # 400 px of 1e6 -> tiny
        GroundTruth((100.0, 100.0, 140.0, 140.0), "product"),  # 1600 px -> small
    ]
    preds = [product((100.0, 100.0, 140.0, 140.0))]
    result = recall_by_size(preds, truths, image_area=1_000_000.0)
    assert result["tiny"]["recall"] == 0.0
    assert result["small"]["recall"] == 1.0


def test_saturation_flags_images_at_the_cap():
    result = saturation([300, 12, 299, 300], cap=300)
    assert result["images_at_cap"] == 2
    assert result["fraction_at_cap"] == 0.5


def test_annotation_audit_reports_covered_area_fraction():
    truths = [GroundTruth((0.0, 0.0, 10.0, 10.0), "product"),
              GroundTruth((20.0, 20.0, 30.0, 30.0), "product")]
    result = annotation_audit(truths, image_area=1000.0)
    assert result["labelled_products"] == 2
    assert result["labelled_area_fraction"] == pytest.approx(0.2, abs=1e-6)


def test_annotation_audit_handles_empty_ground_truth():
    assert annotation_audit([], image_area=100.0)["labelled_products"] == 0

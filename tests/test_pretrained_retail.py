"""Contract tests for the pretrained-retail benchmark (no network, no torch)."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))

from shelfsense.data.public_shelf import ShelfImage, _boxes_from_1000, provenance  # noqa: E402


def test_boxes_from_1000_treats_tuple_as_xyxy_in_square_space():
    # The pack normalises both axes to 0-1000; a box [100, 500, 200, 750] on a
    # 800x1000 image spans x 80-160 px and y 500-750 px.
    boxes = _boxes_from_1000(json.dumps([{"bbox_1000": [100, 500, 200, 750]}]), 800, 1000)
    assert boxes == [(80.0, 500.0, 160.0, 750.0)]


def test_boxes_from_1000_accepts_a_list():
    boxes = _boxes_from_1000([{"bbox_1000": [0, 0, 1000, 1000]}], 640, 480)
    assert boxes == [(0.0, 0.0, 640.0, 480.0)]


def test_shelf_image_ground_truth_uses_one_class():
    item = ShelfImage(image_id="a", image=np.zeros((10, 10, 3), np.uint8), boxes=[(1, 1, 5, 5)])
    truth = item.ground_truth()
    assert list(truth) == ["a"]
    assert truth["a"][0].label == "product"


def test_provenance_reports_licence_and_counts():
    items = [ShelfImage(image_id=str(i), image=np.zeros((4, 4, 3), np.uint8),
                        boxes=[(0, 0, 1, 1)], licence="CC-BY-4.0", attribution="someone",
                        extra={"pack_url": "u", "pack_sha256": "abc"}) for i in range(3)]
    summary = provenance(items)
    assert summary["images"] == 3
    assert summary["boxes"] == 3
    assert summary["licence"] == "CC-BY-4.0"
    assert summary["pack_sha256"] == "abc"


def test_detr_background_label_is_filtered():
    from shelfsense.infer.detr_hf import is_background_label

    assert is_background_label("LABEL_0") is True
    assert is_background_label("label_0") is True
    assert is_background_label("SKU Item") is False


def test_summary_omits_ap_for_partially_annotated_sets():
    import run_pretrained_retail as bench

    results = {
        "generated_at": "2026-12-29T00:00:00+00:00",
        "machine": {"platform": "test", "cpus": 4, "python": "3.12", "torch": "2.16"},
        "sets": {
            "real-datto": {
                "label": "partial",
                "provenance": {"licence": "CC-BY-4.0", "attribution": "a", "images": 2,
                               "boxes": 120, "pack_url": "u", "pack_sha256": "d" * 64},
                "full_annotation": False,
                "models": {"detr-sku110k": {
                    "detections_per_image": 386.0, "annotated_boxes_per_image": 60.0,
                    "count_ratio": 6.43, "recall_of_annotated": 0.86, "mAP50": None,
                    "mAP50_95": None, "precision_at_threshold": None,
                    "latency_ms": {"p50": 1588.0, "p95": 1700.0, "max": 1800.0}}},
            }
        },
    }
    text = bench.render_summary(results)
    assert "real-datto" in text
    assert "Precision and AP are omitted" in text
    assert "| detr-sku110k | 386.0 |" in text


def test_harness_reports_every_configured_model():
    import run_pretrained_retail as bench

    assert bench.SCORE_THRESHOLD == 0.3
    models = bench.build_models(["empty"], Path("."))
    assert "empty-floor" in models

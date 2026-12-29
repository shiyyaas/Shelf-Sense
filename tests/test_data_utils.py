"""Licence guards, schema validation, leakage-safe splits and format conversion."""

import json

import jsonschema
import numpy as np
import pytest
from PIL import Image

from shelfsense.data.convert import coco_to_yolo, yolo_to_coco
from shelfsense.data.manifest import Manifest
from shelfsense.data.planogram import Planogram
from shelfsense.data.splits import Record, assert_no_group_leakage, split_records
from shelfsense.data.synthetic import generate_scene
from shelfsense.data.validate import validate_coco

MANIFEST = {
    "dataset_id": "demo", "origin": "synthetic", "version": "1", "license": "CC0-1.0",
    "commercial_use": True, "classes": ["a", "b"], "images": 10,
    "splits": {"train": 7, "val": 1, "test": 2}, "annotation_format": "coco", "sharing": "public",
}


def test_manifest_rejects_non_commercial_dataset_for_deployment():
    payload = dict(MANIFEST, commercial_use=False, license="CC-BY-NC-4.0")
    manifest = Manifest.from_dict(payload)
    with pytest.raises(PermissionError):
        manifest.require_commercial_use()


def test_manifest_schema_rejects_missing_fields():
    with pytest.raises(jsonschema.ValidationError):
        Manifest.from_dict({"dataset_id": "x"})


def test_planogram_schema_rejects_incomplete_payload():
    with pytest.raises(jsonschema.ValidationError):
        Planogram.from_dict({"planogram_id": "p"})


def test_planogram_staleness_is_computed_from_valid_from():
    planogram = Planogram.from_dict({
        "planogram_id": "p", "store_id": "s", "bay_id": "b", "valid_from": "2026-01-01",
        "rows": [{"row_id": "r", "slots": [{"slot_id": "s1", "expected_sku": "a",
                                            "capacity_facings": 2,
                                            "polygon": [[0, 0], [1, 0], [1, 1], [0, 1]]}]}],
    })
    assert planogram.is_stale("2026-02-01", max_age_days=90) is False
    assert planogram.is_stale("2026-12-01", max_age_days=90) is True


@pytest.mark.parametrize("seed", [0, 1, 2, 3])
def test_splits_never_separate_a_group(seed):
    records = [Record(f"img{i}", f"session{i // 9}", f"bay{i // 3}", ("a",)) for i in range(36)]
    result = split_records(records, seed=seed)
    assert_no_group_leakage(result)
    assert len(result.train) + len(result.val) + len(result.test) == 36


def test_near_duplicate_images_across_splits_are_refused(tmp_path):
    image = Image.fromarray(generate_scene(seed=5, width=320, height=180).image)
    first = tmp_path / "a.jpg"
    second = tmp_path / "b.jpg"
    image.save(first, quality=95)
    image.save(second, quality=60)
    records = [
        Record("a", "s1", "b1", ("x",), str(first)),
        Record("b", "s2", "b2", ("x",), str(second)),
    ]
    with pytest.raises(ValueError, match="near-duplicate"):
        split_records(records, ratios=(0.5, 0.5, 0.0), seed=0)


def test_coco_yolo_round_trip_preserves_boxes(tmp_path):
    coco = generate_scene(seed=6, rows=1, slots_per_row=3).coco()
    coco_to_yolo(coco, tmp_path)
    dataset = json.loads((tmp_path / "dataset.json").read_text())
    labels = {}
    for image in dataset["images"]:
        label_path = tmp_path / "labels" / f"{image['file_name'].rsplit('.', 1)[0]}.txt"
        labels[str(image["id"])] = label_path.read_text().splitlines()
    restored = yolo_to_coco(dataset, labels)
    original = sorted(tuple(round(v, 2) for v in a["bbox"]) for a in coco["annotations"])
    rebuilt = sorted(tuple(round(v, 2) for v in a["bbox"]) for a in restored["annotations"])
    assert len(original) == len(rebuilt)
    for left, right in zip(original, rebuilt):
        assert left == pytest.approx(right, abs=0.05)


def test_validation_catches_out_of_bounds_and_duplicate_ids():
    coco = {
        "images": [{"id": 1, "file_name": "a.jpg", "width": 100, "height": 100}],
        "categories": [{"id": 1, "name": "a"}],
        "annotations": [
            {"id": 1, "image_id": 1, "category_id": 1, "bbox": [90, 90, 40, 40]},
            {"id": 1, "image_id": 1, "category_id": 1, "bbox": [0, 0, -5, 10]},
        ],
    }
    report = validate_coco(coco)
    assert not report.ok
    assert any("outside the image" in error for error in report.errors)
    assert any("duplicate annotation id" in error for error in report.errors)
    assert any("non-positive size" in error for error in report.errors)


def test_validation_accepts_clean_synthetic_annotations():
    report = validate_coco(generate_scene(seed=7, rows=2, slots_per_row=3).coco())
    assert report.ok
    assert report.stats["annotations"] > 0

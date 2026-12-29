"""Tests for the YOLO11 ONNX adapter: decode geometry, NMS and hash gating."""

from __future__ import annotations

import numpy as np
import pytest

from shelfsense.infer.yolo_ultra_onnx import Yolo11Sku110kDetector, sha256_file


class FakeSession:
    """Stands in for an ONNX session so the decode can be tested without weights."""

    def __init__(self, rows: np.ndarray, input_size: int = 640):
        self.rows = rows
        self.input_name = "images"
        self._shape = [1, 3, input_size, input_size]

    def get_inputs(self):
        class Input:
            name = "images"
            shape = self._shape

        return [Input()]

    def run(self, _, feeds):
        # Real export layout is [1, 4 + classes, anchors]; transpose to match it.
        return [np.asarray(self.rows, dtype=np.float32).T[None, ...]]


def make_detector(rows, tmp_path, **kwargs):
    weights = tmp_path / "fake.onnx"
    weights.write_bytes(b"not-a-real-model")
    detector = Yolo11Sku110kDetector.__new__(Yolo11Sku110kDetector)
    detector.path = weights
    detector.name = "yolo11n-sku110k-640"
    detector.score_threshold = kwargs.get("score_threshold", 0.3)
    detector.iou_threshold = kwargs.get("iou_threshold", 0.5)
    detector.max_detections = kwargs.get("max_detections", 300)
    detector.expected_sha256 = None
    detector.sha256 = "test"
    detector.session = FakeSession(np.asarray(rows, dtype=np.float32))
    detector.input_name = "images"
    detector.input_size = 640
    return detector


def test_decode_maps_centre_box_back_to_image_pixels(tmp_path):
    # 640x640 input, one anchor dead centre, 64x64 box, score 0.9.
    rows = [[320.0, 320.0, 64.0, 64.0, 0.9]]
    detector = make_detector(rows, tmp_path)
    image = np.zeros((640, 640, 3), dtype=np.uint8)
    detections = detector.predict(image)
    assert len(detections) == 1
    x0, y0, x1, y1 = detections[0].box
    assert (x0, y0, x1, y1) == pytest.approx((288.0, 288.0, 352.0, 352.0))
    assert detections[0].label == "product"


def test_decode_scales_boxes_for_a_larger_source_image(tmp_path):
    """A 1280-wide image is downscaled by 2, so boxes must be scaled back up by 2."""
    rows = [[320.0, 320.0, 64.0, 64.0, 0.9]]
    detector = make_detector(rows, tmp_path)
    image = np.zeros((720, 1280, 3), dtype=np.uint8)
    x0, y0, x1, y1 = detector.predict(image)[0].box
    assert x1 - x0 == pytest.approx(128.0, abs=1.0)
    assert y1 - y0 == pytest.approx(128.0, abs=1.0)


def test_low_scores_are_dropped(tmp_path):
    rows = [[320.0, 320.0, 64.0, 64.0, 0.1]]
    detector = make_detector(rows, tmp_path, score_threshold=0.3)
    assert detector.predict(np.zeros((640, 640, 3), np.uint8)) == []


def test_nms_collapses_overlapping_boxes_on_one_product(tmp_path):
    rows = [[320.0, 320.0, 64.0, 64.0, 0.9], [322.0, 321.0, 64.0, 64.0, 0.8]]
    detector = make_detector(rows, tmp_path)
    assert len(detector.predict(np.zeros((640, 640, 3), np.uint8))) == 1


def test_separate_products_survive_nms(tmp_path):
    rows = [[100.0, 100.0, 40.0, 40.0, 0.9], [500.0, 500.0, 40.0, 40.0, 0.8]]
    detector = make_detector(rows, tmp_path)
    assert len(detector.predict(np.zeros((640, 640, 3), np.uint8))) == 2


def test_max_detections_caps_the_output(tmp_path):
    rows = [[float(20 + 10 * i), 320.0, 6.0, 40.0, 0.9] for i in range(60)]
    detector = make_detector(rows, tmp_path, max_detections=10, iou_threshold=0.99)
    assert len(detector.predict(np.zeros((640, 640, 3), np.uint8))) == 10


def test_boxes_are_clipped_to_the_image(tmp_path):
    rows = [[5.0, 5.0, 100.0, 100.0, 0.9]]
    detector = make_detector(rows, tmp_path)
    x0, y0, x1, y1 = detector.predict(np.zeros((480, 640, 3), np.uint8))[0].box
    assert min(x0, y0) >= 0.0
    assert max(x1, y1) <= 640.0


def test_wrong_checksum_is_rejected(tmp_path):
    weights = tmp_path / "sku110k-yolo11-n640.onnx"
    weights.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="does not match the published"):
        Yolo11Sku110kDetector(weights, variant="n")


def test_sha256_file_matches_hashlib(tmp_path):
    import hashlib

    target = tmp_path / "blob.bin"
    target.write_bytes(b"shelfsense")
    assert sha256_file(target) == hashlib.sha256(b"shelfsense").hexdigest()

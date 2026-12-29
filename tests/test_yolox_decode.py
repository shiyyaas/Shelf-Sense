"""YOLOX decode and NMS, checked against hand-computed geometry."""

import numpy as np
import pytest

from shelfsense.infer.yolox_onnx import decode_raw, grid_layout, letterbox, nms_per_class


def test_anchor_counts_match_shipped_models():
    assert grid_layout(416).count == 3549
    assert grid_layout(640).count == 8400


def test_decode_maps_offset_to_absolute_box():
    layout = grid_layout(416)
    out = np.zeros((layout.count, 85), dtype=np.float32)
    out[:, 4] = -10.0
    index = 10 * 52 + 20  # row 10, column 20 in the stride-8 branch
    out[index, 0:4] = [0.5, 0.5, 0.0, 0.0]
    out[index, 4] = 0.9
    out[index, 5 + 7] = 0.8
    decoded = decode_raw(out, layout)[index]
    assert decoded[:4] == pytest.approx([160.0, 80.0, 168.0, 88.0])
    assert decoded[4] == pytest.approx(0.72)
    assert decoded[5] == 7


def test_decode_rejects_wrong_anchor_count():
    with pytest.raises(ValueError):
        decode_raw(np.zeros((10, 85), dtype=np.float32), grid_layout(416))


def test_nms_suppresses_overlap_and_keeps_other_classes():
    boxes = np.array([[0, 0, 10, 10], [1, 1, 11, 11], [50, 50, 60, 60]], dtype=np.float32)
    scores = np.array([0.9, 0.8, 0.7], dtype=np.float32)
    labels = np.array([0, 0, 1])
    keep = nms_per_class(boxes, scores, labels, iou_threshold=0.5)
    assert list(keep) == [0, 2]


def test_letterbox_keeps_aspect_ratio_and_reports_padding():
    image = np.zeros((100, 200, 3), dtype=np.uint8)
    canvas, ratio, pad_x, pad_y = letterbox(image, 416)
    assert canvas.shape == (416, 416, 3)
    assert ratio == pytest.approx(416 / 200)
    assert pad_y > 0 and pad_x == 0

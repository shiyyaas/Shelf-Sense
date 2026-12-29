"""The gate must reject unreadable frames without ever consulting detections."""

import numpy as np

from shelfsense.analysis.visibility import assess_frame, laplacian_variance, region_obstruction_fraction
from shelfsense.data.synthetic import generate_scene


def test_flat_frame_is_not_assessable():
    flat = np.full((120, 160, 3), 130, dtype=np.uint8)
    report = assess_frame(flat)
    assert not report.assessable
    assert "blurred" in report.reasons


def test_blocked_scene_is_not_assessable():
    scene = generate_scene(seed=1, blocked=True, width=640, height=360)
    report = assess_frame(scene.image)
    assert not report.assessable
    assert "occluded" in report.reasons


def test_clean_scene_is_assessable():
    scene = generate_scene(seed=2, width=640, height=360)
    assert assess_frame(scene.image).assessable


def test_blurred_scene_is_rejected():
    scene = generate_scene(seed=3, blur_radius=6.0, width=640, height=360)
    assert not assess_frame(scene.image).assessable


def test_laplacian_variance_orders_sharp_above_blurred():
    scene = generate_scene(seed=4, width=640, height=360)
    gray = scene.image.astype(np.float32) @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    blurred = generate_scene(seed=4, blur_radius=5.0, width=640, height=360)
    gray_blurred = blurred.image.astype(np.float32) @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    assert laplacian_variance(gray) > laplacian_variance(gray_blurred)


def test_region_obstruction_detects_dark_patch_only():
    image = np.full((100, 100, 3), 220, dtype=np.uint8)
    image[0:50, 0:50] = (52, 52, 58)
    assert region_obstruction_fraction(image, (0.0, 0.0, 0.5, 0.5)) > 0.9
    assert region_obstruction_fraction(image, (0.5, 0.5, 1.0, 1.0)) < 0.1

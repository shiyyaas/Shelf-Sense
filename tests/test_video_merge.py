"""No-double-count contract for video observations."""

import numpy as np

from shelfsense.infer.base import Detection
from shelfsense.video import ObservationMerger, frame_motion, iou, sample_frame_indices


def det(box, score=0.9):
    return Detection(box, score, "product")


def test_same_product_in_three_frames_is_counted_once():
    merger = ObservationMerger(min_hits=2)
    for frame in range(3):
        merger.add_frame(frame, [det((10.0, 10.0, 50.0, 60.0))])
    assert merger.count() == 1
    assert merger.summary()["raw_detections"] == 3


def test_two_products_stay_two_tracks():
    merger = ObservationMerger(min_hits=2)
    for frame in range(2):
        merger.add_frame(frame, [det((10.0, 10.0, 50.0, 60.0)), det((100.0, 10.0, 140.0, 60.0))])
    assert merger.count() == 2


def test_single_frame_appearance_is_not_counted():
    merger = ObservationMerger(min_hits=2)
    merger.add_frame(0, [det((10.0, 10.0, 50.0, 60.0))])
    assert merger.count() == 0


def test_fast_motion_creates_a_new_track_rather_than_a_false_match():
    merger = ObservationMerger(min_hits=2, iou_threshold=0.3)
    merger.add_frame(0, [det((10.0, 10.0, 50.0, 60.0))])
    merger.add_frame(1, [det((300.0, 10.0, 340.0, 60.0))])
    assert len(merger.tracks) == 2


def test_gap_limit_closes_old_tracks():
    merger = ObservationMerger(min_hits=1, max_gap_frames=1)
    merger.add_frame(0, [det((10.0, 10.0, 50.0, 60.0))])
    merger.add_frame(5, [det((10.0, 10.0, 50.0, 60.0))])
    assert len(merger.tracks) == 2


def test_sample_indices_include_first_and_last():
    indices = sample_frame_indices(total_frames=100, fps=25.0, every_s=1.0)
    assert indices[0] == 0 and indices[-1] == 99
    assert indices == [0, 25, 50, 75, 99]


def test_sample_indices_handle_short_clips():
    assert sample_frame_indices(total_frames=3, fps=30.0, every_s=2.0) == [0, 2]


def test_iou_is_bounded():
    assert iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
    assert iou((0, 0, 10, 10), (20, 20, 30, 30)) == 0.0


def test_motion_metric_distinguishes_frames():
    a = np.zeros((8, 8, 3), np.uint8)
    b = np.full((8, 8, 3), 255, np.uint8)
    assert frame_motion(a, a) == 0.0
    assert frame_motion(a, b) > 0.9

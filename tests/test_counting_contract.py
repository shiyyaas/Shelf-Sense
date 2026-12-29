"""R05 counting contract: three states, no silent zeros, unknown products separated."""

from shelfsense.analysis.counting import (
    MEASURED,
    NOT_ASSESSABLE,
    build_counting_result,
    count_by_label,
)
from shelfsense.infer.base import Detection


def detections():
    return [
        Detection((0, 0, 5, 5), 0.9, "sku-a"),
        Detection((6, 0, 11, 5), 0.8, "sku-a"),
        Detection((12, 0, 17, 5), 0.4, "sku-b"),
        Detection((18, 0, 23, 5), 0.2, "sku-b"),
        Detection((24, 0, 29, 5), 0.95, "unknown-product"),
    ]


def test_counts_respect_threshold_and_exclude_unknown():
    counts = count_by_label(detections(), min_score=0.3)
    assert counts == {"sku-a": 2, "sku-b": 1}


def test_assessable_frame_is_measured():
    result = build_counting_result(detections(), assessable=True)
    assert result.state == MEASURED
    assert result.total == 3


def test_blocked_frame_never_reports_zero_counts():
    result = build_counting_result(detections(), assessable=False, reasons=("occluded",))
    assert result.state == NOT_ASSESSABLE
    assert result.counts == {}
    assert result.reasons == ("occluded",)


def test_blocked_frame_carries_previous_counts_as_stale_reference():
    previous = build_counting_result(detections(), assessable=True)
    blocked = build_counting_result([], assessable=False, previous=previous)
    assert blocked.state == NOT_ASSESSABLE
    assert blocked.counts == {}
    assert blocked.previous_counts == {"sku-a": 2, "sku-b": 1}


def test_previous_not_assessable_does_not_leak_stale_counts():
    blocked = build_counting_result([], assessable=False)
    again = build_counting_result([], assessable=False, previous=blocked)
    assert again.previous_counts == {}

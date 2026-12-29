"""The benchmark harness must run and keep its baselines honest."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))

import run_cpu_benchmark as bench  # noqa: E402

from shelfsense.infer.stub import EmptyDetector  # noqa: E402


def test_empty_detector_scores_the_degenerate_floor():
    scenes = bench.build_scenes(2, seed=99)
    result = bench.evaluate_pipeline(EmptyDetector(), scenes)
    assert result["counting"]["wape"] == 1.0
    # Predicting nothing is not a neutral strategy: every slot becomes "empty", which
    # scores worse than the constant always-occupied baseline. This is why baselines
    # are reported next to every slot metric.
    assert result["slots"]["accuracy"] < result["slot_baselines"]["always_occupied"]["accuracy"]
    assert result["frame_states"]["measured"] == 2
    assert result["coverage"]["coverage"] == 1.0
    assert result["coverage"]["false_refusals_on_clean_frames"] == 0


def test_detection_metrics_present_for_every_detector():
    scenes = bench.build_scenes(2, seed=98)
    metrics = bench.evaluate_detector(EmptyDetector(), scenes)
    assert metrics["mAP50"] == 0.0
    assert "conventions" in metrics


def test_summary_renderer_mentions_data_source():
    scenes = bench.build_scenes(1, seed=97)
    results = {
        "generated_at": "2026-12-29T00:00:00+00:00",
        "data_source": "synthetic",
        "data_note": "rendered scenes",
        "machine": bench.machine_description(),
        "protocol": {"scenes": 1, "repeats": 1, "seed": 1, "scene_conditions": ["plain"]},
        "detectors": {"empty": {"latency": {}, "detection": bench.evaluate_detector(EmptyDetector(), scenes),
                                "pipeline": bench.evaluate_pipeline(EmptyDetector(), scenes)}},
    }
    text = bench.render_summary(results)
    assert "synthetic" in text
    assert "| empty |" in text


def test_refused_frames_are_not_scored_as_zero_counts():
    """A degraded frame must leave the count metrics, not contribute a fake zero."""
    scenes = bench.build_scenes(6, seed=96)  # includes a blurred scene
    result = bench.evaluate_pipeline(EmptyDetector(), scenes)
    coverage = result["coverage"]
    assert coverage["refused_degraded_frames"] >= 1
    assert coverage["frames_measured"] < coverage["frames_assessable_in_truth"]
    assert result["counting"]["n_pairs"] > 0

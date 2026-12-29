"""End to end on synthetic scenes: the contracts hold under the real wiring."""

import numpy as np
import pytest

from shelfsense.analysis.counting import MEASURED, NOT_ASSESSABLE
from shelfsense.analysis.slots import NOT_ASSESSABLE as SLOT_NOT_ASSESSABLE
from shelfsense.data.planogram import Planogram
from shelfsense.data.synthetic import PALETTE, generate_scene
from shelfsense.evaluation.counting import count_metrics
from shelfsense.infer.colour import ColourBlobDetector
from shelfsense.pipeline import AnalysisConfig, analyze_frame, summarize_states
from shelfsense.visualize import render_overlay


def analyse(seed: int, **scene_kwargs) -> tuple[dict, object]:
    scene = generate_scene(seed=seed, width=960, height=540, **scene_kwargs)
    planogram = Planogram.from_dict(scene.planogram())
    observation = analyze_frame(
        scene.image, ColourBlobDetector(PALETTE), planogram,
        observation_id=f"obs-{seed}", observed_at="2026-12-29",
        config=AnalysisConfig(min_score=0.3),
    )
    return observation, scene


def test_plain_scene_counts_close_to_truth():
    truth_counts, predicted_counts = {}, {}
    for seed in range(4):
        observation, scene = analyse(seed)
        assert observation["counting"]["state"] == MEASURED
        truth_counts[str(seed)] = scene.truth_counts()
        predicted_counts[str(seed)] = observation["counting"]["counts"]
    metrics = count_metrics(truth_counts, predicted_counts)
    assert metrics["wape"] < 0.15, metrics


def test_slot_states_mostly_correct_on_plain_scenes():
    correct = total = 0
    for seed in range(4):
        observation, scene = analyse(seed)
        truth = scene.slot_states()
        for slot_id, actual in truth.items():
            total += 1
            correct += observation["slots"][slot_id]["state"] == actual
    assert correct / total > 0.85


def test_blocked_scene_produces_no_zero_counts():
    observation, _ = analyse(11, blocked=True)
    assert observation["counting"]["state"] == NOT_ASSESSABLE
    assert observation["counting"]["counts"] == {}
    assert {r["state"] for r in observation["slots"].values()} == {SLOT_NOT_ASSESSABLE}


def test_observation_records_provenance():
    observation, _ = analyse(2)
    assert observation["source"] == "synthetic"
    assert observation["data_label"] == "synthetic"
    assert observation["model"]["licence"]
    assert observation["planogram"]["planogram_id"]
    assert observation["schema_version"] == "shelfsense.observation.v1"


def test_overlay_renders(tmp_path):
    observation, scene = analyse(3)
    observation["slot_polygons"] = {
        slot.slot_id: [list(p) for p in slot.polygon]
        for slot in Planogram.from_dict(scene.planogram()).slots()
    }
    out = render_overlay(scene.image, observation, tmp_path / "overlay.jpg")
    assert out.exists() and out.stat().st_size > 1000

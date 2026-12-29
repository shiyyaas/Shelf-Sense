#!/usr/bin/env python3
"""CPU inference and pipeline benchmark on synthetic shelf scenes.

Three things are measured separately and never mixed:

1. latency and footprint of pretrained detectors on this machine;
2. detection accuracy of those detectors against synthetic ground truth, which
   quantifies domain shift rather than detector quality;
3. counting and slot-state accuracy of the pipeline, run with a controlled
   colour baseline and with the degenerate empty detector as the floor.

Every number is written with `data_source: synthetic` and a machine description.
Nothing here is a store measurement.
"""

from __future__ import annotations

import sys
from pathlib import Path as _Path

sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))

import argparse
import hashlib
import json
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from shelfsense.analysis.counting import MEASURED, NOT_ASSESSABLE, build_counting_result
from shelfsense.analysis.slots import NOT_ASSESSABLE as SLOT_NOT_ASSESSABLE
from shelfsense.analysis.slots import analyse_slots
from shelfsense.analysis.visibility import assess_frame
from shelfsense.data.planogram import Planogram
from shelfsense.data.synthetic import PALETTE, generate_scene
from shelfsense.evaluation.counting import count_metrics
from shelfsense.evaluation.detection import GroundTruth, evaluate_detection
from shelfsense.evaluation.latency import peak_rss_mb, summarize
from shelfsense.evaluation.slots import baseline_metrics, binary_metrics, slot_metrics
from shelfsense.infer.base import Detection
from shelfsense.infer.colour import ColourBlobDetector
from shelfsense.infer.stub import EmptyDetector

CONDITIONS = (
    {"name": "plain"},
    {"name": "glare", "glare": 0.7},
    {"name": "blur", "blur_radius": 4.0},
    {"name": "noise", "noise": 0.05},
    {"name": "dense", "slots_per_row": 8, "capacity_range": (3, 4)},
)


def build_scenes(count: int, seed: int = 0, width: int = 1280, height: int = 720) -> list[dict]:
    scenes = []
    for index in range(count):
        condition = CONDITIONS[index % len(CONDITIONS)]
        params = {k: v for k, v in condition.items() if k != "name"}
        blocked = index % 12 == 11
        scene = generate_scene(
            seed=seed + index,
            width=width,
            height=height,
            rows=3,
            slots_per_row=params.pop("slots_per_row", 6),
            capacity_range=params.pop("capacity_range", (2, 4)),
            blocked=blocked,
            **params,
        )
        scenes.append({
            "id": f"scene_{index:03d}",
            "scene": scene,
            "condition": condition["name"],
            "planogram": Planogram.from_dict(scene.planogram(planogram_id=f"syn-{index:03d}")),
        })
    return scenes


def ground_truth(scene) -> dict[str, list[GroundTruth]]:
    gts = [GroundTruth(box=tuple(det["box"]), label=det["sku"]) for det in scene.detections_truth]
    return {scene.meta.get("file_name", "synthetic"): gts}


def measure_latency(detector, images: list[np.ndarray], repeats: int) -> dict:
    cold_ms = None
    timings = []
    for repeat in range(repeats):
        for image in images:
            start = time.perf_counter()
            detector.predict(image)
            elapsed = (time.perf_counter() - start) * 1000.0
            if cold_ms is None:
                cold_ms = elapsed
            else:
                timings.append(elapsed)
    summary = summarize(timings).as_dict() if timings else {}
    summary["cold_ms"] = round(cold_ms, 2) if cold_ms is not None else None
    summary["peak_rss_mb"] = round(peak_rss_mb(), 1)
    return summary


def evaluate_detector(detector, scenes: list[dict], score_threshold: float = 0.3) -> dict:
    predictions: dict[str, list[Detection]] = {}
    truths: dict[str, list[GroundTruth]] = {}
    for item in scenes:
        scene = item["scene"]
        image_id = item["id"]
        scene.meta["file_name"] = image_id
        truths[image_id] = [
            GroundTruth(box=tuple(det["box"]), label=det["sku"]) for det in scene.detections_truth
        ]
        predictions[image_id] = detector.predict(scene.image)
    classes = tuple(sorted({g.label for gts in truths.values() for g in gts}))
    return evaluate_detection(predictions, truths, classes=classes, score_threshold=score_threshold)


def evaluate_pipeline(detector, scenes: list[dict], score_threshold: float = 0.3) -> dict:
    """Measure the pipeline on frames it agreed to assess, and report coverage separately.

    A refused frame is not a zero count, so it must not be scored as one: that would
    reward a system for refusing everything. Coverage and false refusals carry that
    information instead, and count/slot metrics use only measured frames.
    """
    truth_counts: dict[str, dict[str, int]] = {}
    predicted_counts: dict[str, dict[str, int]] = {}
    truth_states: dict[str, str] = {}
    predicted_states: dict[str, str] = {}
    frame_states: dict[str, str] = {}
    truth_assessable: list[str] = []
    false_refusals: list[str] = []
    degraded_refusals: list[str] = []

    for item in scenes:
        scene = item["scene"]
        image_id = item["id"]
        blocked = bool(scene.meta.get("blocked"))
        degraded = blocked or float(scene.meta.get("blur_radius", 0.0)) > 0
        visibility = assess_frame(scene.image)
        detections = detector.predict(scene.image)
        counting = build_counting_result(
            detections,
            assessable=visibility.assessable,
            reasons=visibility.reasons,
            min_score=score_threshold,
        )
        slots = analyse_slots(
            detections, item["planogram"], scene.image, frame_assessable=visibility.assessable
        )
        frame_states[image_id] = counting.state
        if blocked:
            continue
        truth_assessable.append(image_id)
        if counting.state != MEASURED:
            (degraded_refusals if degraded else false_refusals).append(image_id)
            continue
        truth_counts[image_id] = scene.truth_counts()
        predicted_counts[image_id] = counting.counts
        for slot_id, actual in scene.slot_states().items():
            key = f"{image_id}:{slot_id}"
            truth_states[key] = actual
            predicted_states[key] = slots[slot_id].state

    measured = len(truth_assessable) - len(degraded_refusals) - len(false_refusals)
    result = {
        "frame_states": {
            "measured": sum(1 for s in frame_states.values() if s == MEASURED),
            "not_assessable": sum(1 for s in frame_states.values() if s == NOT_ASSESSABLE),
            "total": len(frame_states),
        },
        "coverage": {
            "frames_assessable_in_truth": len(truth_assessable),
            "frames_measured": measured,
            "coverage": round(measured / max(len(truth_assessable), 1), 4),
            "refused_degraded_frames": len(degraded_refusals),
            "false_refusals_on_clean_frames": len(false_refusals),
            "false_refusal_ids": false_refusals[:5],
        },
        "counting": count_metrics(truth_counts, predicted_counts),
        "slots": slot_metrics(truth_states, predicted_states),
        "slot_baselines": {
            "always_occupied": baseline_metrics(truth_states, "occupied"),
            "always_empty": baseline_metrics(truth_states, "empty"),
        },
        "empty_slots": binary_metrics(truth_states, predicted_states, "empty"),
        "misplaced_slots": binary_metrics(truth_states, predicted_states, "misplaced"),
    }
    result["slots"].pop("confusion", None)
    for key in ("always_occupied", "always_empty"):
        result["slot_baselines"][key].pop("confusion", None)
    result["slots_by_condition"] = _slot_metrics_by_condition(
        [item for item in scenes if item["id"] in truth_counts], predicted_states
    )
    return result


def _slot_metrics_by_condition(scenes: list[dict], predicted_states: dict[str, str]) -> dict:
    buckets: dict[str, tuple[dict[str, str], dict[str, str]]] = {}
    for item in scenes:
        truth_bucket, pred_bucket = buckets.setdefault(item["condition"], ({}, {}))
        for slot_id, actual in item["scene"].slot_states().items():
            key = f"{item['id']}:{slot_id}"
            truth_bucket[key] = actual
            pred_bucket[key] = predicted_states[key]
    out = {}
    for condition, (truth_bucket, pred_bucket) in buckets.items():
        metrics = slot_metrics(truth_bucket, pred_bucket)
        metrics.pop("confusion", None)
        out[condition] = metrics
    return out


def machine_description() -> dict:
    import os

    return {
        "platform": platform.platform(),
        "processor": platform.processor() or "unknown",
        "cpu_count": os.cpu_count(),
        "python": platform.python_version(),
        "numpy": np.__version__,
    }


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenes", type=int, default=20)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--model-dir", default=".cache")
    parser.add_argument("--out", default="docs/research/assets/benchmark-cpu")
    parser.add_argument("--latency-images", type=int, default=4)
    args = parser.parse_args(argv)

    scenes = build_scenes(args.scenes, seed=args.seed)
    latency_images = [item["scene"].image for item in scenes[: args.latency_images]]

    detectors = [EmptyDetector(), ColourBlobDetector(PALETTE)]
    model_dir = Path(args.model_dir)
    onnx_models = []
    for name in ("yolox_tiny.onnx", "yolox_s.onnx"):
        path = model_dir / name
        if path.exists():
            from shelfsense.infer.yolox_onnx import YoloxOnnxDetector

            detectors.append(YoloxOnnxDetector(path))
            onnx_models.append({"file": name, "size_mb": round(path.stat().st_size / 1e6, 1),
                                "sha256": file_sha256(path)})

    results = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "data_source": "synthetic",
        "data_note": (
            "Rendered shelf scenes with exact ground truth. Not store imagery; results describe "
            "pipeline behaviour and domain shift, never retail performance."
        ),
        "protocol": {
            "scenes": args.scenes,
            "repeats": args.repeats,
            "seed": args.seed,
            "scene_conditions": [c["name"] for c in CONDITIONS],
            "score_threshold": 0.3,
            "iou": "0.5 sweep to 0.95, 101-point AP",
            "image_size": "1280x720",
        },
        "machine": machine_description(),
        "models": onnx_models,
        "detectors": {},
    }

    for detector in detectors:
        name = detector.info.name
        print(f"[benchmark] {name}", flush=True)
        entry = {
            "info": detector.info.describe(),
            "latency": measure_latency(detector, latency_images, args.repeats),
            "detection": evaluate_detector(detector, scenes),
        }
        entry["pipeline"] = evaluate_pipeline(detector, scenes)
        results["detectors"][name] = entry

    assert results["detectors"], "no detectors ran"

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    (out_dir / "summary.md").write_text(render_summary(results), encoding="utf-8")
    print(json.dumps(render_console(results), indent=1))
    return 0


def render_console(results: dict) -> dict:
    summary = {}
    for name, entry in results["detectors"].items():
        summary[name] = {
            "p50_ms": entry["latency"].get("p50_ms"),
            "p95_ms": entry["latency"].get("p95_ms"),
            "mAP50": entry["detection"].get("mAP50"),
            "count_mae": entry["pipeline"]["counting"].get("mae"),
            "count_wape": entry["pipeline"]["counting"].get("wape"),
            "coverage": entry["pipeline"]["coverage"].get("coverage"),
            "slot_accuracy": entry["pipeline"]["slots"].get("accuracy"),
            "empty_f1": entry["pipeline"]["empty_slots"].get("f1"),
            "misplaced_f1": entry["pipeline"]["misplaced_slots"].get("f1"),
        }
    return {"data_source": results["data_source"], "scenes": results["protocol"]["scenes"], "detectors": summary}


def render_summary(results: dict) -> str:
    lines = [
        "# CPU benchmark results (synthetic data)",
        "",
        f"Generated: {results['generated_at']}  ",
        f"Data source: **{results['data_source']}** — {results['data_note']}",
        "",
        f"Machine: {results['machine']['platform']}, {results['machine']['cpu_count']} CPUs, "
        f"Python {results['machine']['python']}, numpy {results['machine']['numpy']}",
        "",
        f"Protocol: {results['protocol']['scenes']} scenes, {results['protocol']['repeats']} warm repeats, "
        f"seed {results['protocol']['seed']}, conditions "
        f"{', '.join(results['protocol']['scene_conditions'])}.",
        "",
        "## Latency and footprint",
        "",
        "| Detector | cold ms | p50 ms | p95 ms | peak RSS MiB |",
        "|---|---|---|---|---|",
    ]
    for name, entry in results["detectors"].items():
        lat = entry["latency"]
        lines.append(
            f"| {name} | {lat.get('cold_ms')} | {lat.get('p50_ms')} | {lat.get('p95_ms')} | {lat.get('peak_rss_mb')} |"
        )
    lines += [
        "",
        "## Detection accuracy on synthetic scenes",
        "",
        "| Detector | mAP50 | mAP50-95 | precision | recall | macro F1 |",
        "|---|---|---|---|---|---|",
    ]
    for name, entry in results["detectors"].items():
        det = entry["detection"]
        lines.append(
            f"| {name} | {det['mAP50']} | {det['mAP50_95']} | {det['precision_at_threshold']} | "
            f"{det['recall_at_threshold']} | {det['macro_f1']} |"
        )
    lines += [
        "",
        "## Counting and slot states (pipeline, same scenes)",
        "",
        "| Detector | count MAE | WAPE | bias | slot accuracy | empty P/R/F1 | misplaced P/R/F1 |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, entry in results["detectors"].items():
        pipe = entry["pipeline"]
        counting = pipe["counting"]
        empty = pipe["empty_slots"]
        misplaced = pipe["misplaced_slots"]
        lines.append(
            f"| {name} | {counting.get('mae')} | {counting.get('wape')} | {counting.get('bias')} | "
            f"{pipe['slots']['accuracy']} | {empty['precision']}/{empty['recall']}/{empty['f1']} | "
            f"{misplaced['precision']}/{misplaced['recall']}/{misplaced['f1']} |"
        )
    lines += ["", "## Frame coverage (refusal is reported, never scored as zero)", "",
              "| Detector | assessable frames | measured | coverage | refused degraded | false refusals on clean |",
              "|---|---|---|---|---|---|"]
    for name, entry in results["detectors"].items():
        cov = entry["pipeline"]["coverage"]
        lines.append(
            f"| {name} | {cov['frames_assessable_in_truth']} | {cov['frames_measured']} | {cov['coverage']} | "
            f"{cov['refused_degraded_frames']} | {cov['false_refusals_on_clean_frames']} |"
        )
    lines += ["", "## Degenerate slot baselines", "",
              "| Baseline | accuracy | macro F1 |", "|---|---|---|"]
    for name, entry in results["detectors"].items():
        for label, base in entry["pipeline"]["slot_baselines"].items():
            lines.append(f"| {name} / {label} | {base['accuracy']} | {base['macro_f1']} |")
    lines += ["", "## Frame states", "",
              "| Detector | measured frames | not assessable frames |", "|---|---|---|"]
    for name, entry in results["detectors"].items():
        states = entry["pipeline"]["frame_states"]
        lines.append(f"| {name} | {states['measured']} | {states['not_assessable']} |")
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())

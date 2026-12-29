#!/usr/bin/env python3
"""Video proof of concept: sample frames from a pan and merge observations.

A panning camera sees the same product in several frames. Naively summing
per-frame counts multiplies the truth; this measures how much the merger recovers.

The clip is rendered, not filmed: a wide synthetic shelf is cropped by a moving
window. That isolates the sampling and merging logic from detection quality, which
`run_pretrained_retail.py` measures separately.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from shelfsense.data.synthetic import PALETTE, generate_scene  # noqa: E402
from shelfsense.infer.colour import ColourBlobDetector  # noqa: E402
from shelfsense.video import ObservationMerger, sample_frame_indices  # noqa: E402


def pan_frames(scene, window: tuple[int, int], step_px: int) -> list[np.ndarray]:
    """Crop a moving window across the scene, left to right."""
    width, height = window
    max_x = max(0, scene.image.shape[1] - width)
    starts = list(range(0, max_x + 1, step_px)) or [0]
    if starts[-1] != max_x:
        starts.append(max_x)
    return [scene.image[:, x:x + width] for x in starts]


def visible_truth(scene, starts: list[int], width: int) -> int:
    """Products whose box intersects at least one sampled window."""
    boxes = [annotation["bbox"] for annotation in scene.coco()["annotations"]]
    seen = set()
    for x in starts:
        for index, (bx, _by, bw, _bh) in enumerate(boxes):
            if bx + bw > x and bx < x + width:
                seen.add(index)
    return len(seen)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scene-width", type=int, default=3200)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--window", type=int, default=1280)
    parser.add_argument("--step", type=int, default=160)
    parser.add_argument("--min-hits", type=int, default=2)
    parser.add_argument("--iou", type=float, default=0.3)
    parser.add_argument("--out", default="artifacts/video-poc")
    args = parser.parse_args(argv)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    scene = generate_scene(seed=9001, width=args.scene_width, height=args.height)
    frames = pan_frames(scene, (args.window, args.height), args.step)
    width, height = args.window, args.height
    max_x = max(0, scene.image.shape[1] - width)
    starts = list(range(0, max_x + 1, args.step)) or [0]
    if starts[-1] != max_x:
        starts.append(max_x)

    detector = ColourBlobDetector(PALETTE)
    merger = ObservationMerger(iou_threshold=args.iou, min_hits=args.min_hits)
    per_frame_counts = []
    latencies = []
    for index, frame in enumerate(frames):
        started = time.perf_counter()
        detections = detector.predict(frame)
        latencies.append((time.perf_counter() - started) * 1000)
        per_frame_counts.append(len(detections))
        merger.add_frame(index, detections)

    truth = visible_truth(scene, starts, width)
    naive_total = sum(per_frame_counts)
    merged = merger.count()
    summary = merger.summary()
    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "clip": {
            "scene_px": [int(scene.image.shape[1]), int(scene.image.shape[0])],
            "window_px": [width, height],
            "step_px": args.step,
            "frames": len(frames),
            "sampled_every_n_frames": 1,
            "note": "rendered pan, not a filmed shelf",
        },
        "parameters": {"min_hits": args.min_hits, "iou_threshold": args.iou},
        "truth_products_visible": truth,
        "naive_sum_of_frame_counts": naive_total,
        "naive_overcount_factor": round(naive_total / truth, 2) if truth else None,
        "merged_count": merged,
        "merged_error": merged - truth,
        "merged_relative_error": round((merged - truth) / truth, 3) if truth else None,
        "merger": summary,
        "detections_per_frame": round(statistics.mean(per_frame_counts), 1),
        "latency_ms": {"p50": round(statistics.median(latencies), 1)},
    }
    (out_dir / "results.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

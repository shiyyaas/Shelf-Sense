"""Small command line surface for the research prototype.

    python -m shelfsense.cli synth --out data/synthetic --count 12
    python -m shelfsense.cli analyze --image scene.jpg --planogram scene.planogram.json \
        --detector colour --out observation.json --overlay overlay.jpg
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from .data.planogram import Planogram
from .data.synthetic import PALETTE, generate_scene, save_scene
from .infer.colour import ColourBlobDetector
from .infer.stub import EmptyDetector
from .pipeline import AnalysisConfig, analyze_frame, summarize_states
from .visualize import render_overlay


def _cmd_synth(args: argparse.Namespace) -> int:
    out = Path(args.out)
    index = []
    for i in range(args.count):
        scene = generate_scene(
            seed=args.seed + i,
            rows=args.rows,
            slots_per_row=args.slots,
            glare=0.0 if i % 4 else 0.6,
            blur_radius=0.0 if i % 5 else 3.0,
            noise=0.02,
            blocked=(i % 11 == 10),
        )
        paths = save_scene(scene, out, stem=f"scene_{i:03d}")
        index.append({"scene": f"scene_{i:03d}", "split_group": f"synth-session-{i // 4}",
                      "paths": {k: str(v) for k, v in paths.items()}})
    (out / "index.json").write_text(json.dumps({"scenes": index}, indent=1), encoding="utf-8")
    print(f"wrote {len(index)} synthetic scenes to {out}")
    return 0


def _load_detector(name: str, model: str | None):
    if name == "colour":
        return ColourBlobDetector(PALETTE)
    if name == "empty":
        return EmptyDetector()
    if name == "yolox":
        from .infer.yolox_onnx import YoloxOnnxDetector

        if not model:
            raise SystemExit("--model path to a .onnx file is required for --detector yolox")
        return YoloxOnnxDetector(model)
    raise SystemExit(f"unknown detector {name}")


def _cmd_analyze(args: argparse.Namespace) -> int:
    image = np.asarray(Image.open(args.image).convert("RGB"))
    planogram = Planogram.from_file(args.planogram)
    observation = analyze_frame(
        image,
        _load_detector(args.detector, args.model),
        planogram,
        observation_id=args.observation_id,
        observed_at=args.observed_at,
        source=args.source,
        config=AnalysisConfig(min_score=args.min_score),
    )
    observation["slot_polygons"] = {s.slot_id: [list(p) for p in s.polygon] for s in planogram.slots()}
    Path(args.out).write_text(json.dumps(observation, indent=1), encoding="utf-8")
    if args.overlay:
        render_overlay(image, observation, args.overlay)
    print(json.dumps({"counting": observation["counting"], "slot_states": summarize_states(observation)}, indent=1))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="shelfsense")
    sub = parser.add_subparsers(dest="command", required=True)

    synth = sub.add_parser("synth", help="generate synthetic shelf scenes with ground truth")
    synth.add_argument("--out", default="data/synthetic")
    synth.add_argument("--count", type=int, default=6)
    synth.add_argument("--seed", type=int, default=0)
    synth.add_argument("--rows", type=int, default=3)
    synth.add_argument("--slots", type=int, default=6)
    synth.set_defaults(func=_cmd_synth)

    analyze = sub.add_parser("analyze", help="analyse one image against a planogram")
    analyze.add_argument("--image", required=True)
    analyze.add_argument("--planogram", required=True)
    analyze.add_argument("--detector", default="colour", choices=["colour", "empty", "yolox"])
    analyze.add_argument("--model")
    analyze.add_argument("--out", default="observation.json")
    analyze.add_argument("--overlay")
    analyze.add_argument("--observation-id", default="obs-1")
    analyze.add_argument("--observed-at", default="2026-12-29")
    analyze.add_argument("--source", default="synthetic", choices=["synthetic", "store"])
    analyze.add_argument("--min-score", type=float, default=0.3)
    analyze.set_defaults(func=_cmd_analyze)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

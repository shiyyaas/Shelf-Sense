#!/usr/bin/env python3
"""Benchmark existing pretrained retail models on a common protocol.

Question this answers: can ShelfSense ship an already-trained model, or must it
fine-tune? Three families are compared on the same images:

- `detr-sku110k`   DETR-R50 fine-tuned on SKU-110K, Apache-2.0 (retail-trained)
- `grounding-dino` Grounding DINO tiny, Apache-2.0, text prompt, no training
- `yolox-coco`     YOLOX-S on COCO, Apache-2.0 (general-purpose floor)

Two real sets are supported, and they answer different questions:

- `sku110k`  fully annotated, non-commercial. Supports precision and AP.
- `datto`    CC-BY-4.0, commercially usable, but annotates a fixed 60 SKUs per
             image (6-11% of the shelf area), so only recall of annotated SKUs and
             a count ratio are meaningful. Precision is not reported for it.

Synthetic scenes are included as a labelled control.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import resource
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from shelfsense.data.public_shelf import (  # noqa: E402
    load_datto_sample,
    load_sku110k,
    provenance,
)
from shelfsense.data.synthetic import PALETTE, generate_scene  # noqa: E402
from shelfsense.evaluation.counting import count_metrics  # noqa: E402
from shelfsense.evaluation.detection import GroundTruth, evaluate_detection  # noqa: E402
from shelfsense.infer.base import Detection  # noqa: E402
from shelfsense.infer.colour import ColourBlobDetector  # noqa: E402
from shelfsense.infer.stub import EmptyDetector  # noqa: E402
from shelfsense.infer.yolox_onnx import YoloxOnnxDetector  # noqa: E402
from shelfsense.visualize import render_overlay  # noqa: E402

SCORE_THRESHOLD = 0.3


def peak_rss_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def build_models(names: list[str], cache: Path) -> dict:
    models = {}
    for name in names:
        if name == "detr":
            from shelfsense.infer.detr_hf import DetrSku110kDetector

            models["detr-sku110k"] = DetrSku110kDetector(min_score=SCORE_THRESHOLD)
        elif name == "grounding":
            from shelfsense.infer.grounding_dino import GroundingDinoZeroShot

            # 0.3 yields a single box on a 121-product shelf, so the prompt threshold
            # is lowered and recorded: a model that needs this is not a drop-in.
            models["grounding-dino-tiny"] = GroundingDinoZeroShot(box_threshold=0.15, text_threshold=0.15)
        elif name == "yolox":
            weights = cache / "yolox_s.onnx"
            if weights.exists():
                models["yolox-coco-640"] = YoloxOnnxDetector(weights, score_threshold=SCORE_THRESHOLD)
        elif name == "colour":
            models["colour-baseline"] = ColourBlobDetector(PALETTE)
        elif name == "empty":
            models["empty-floor"] = EmptyDetector()
        else:
            raise SystemExit(f"unknown model {name}")
    return models


def load_sets(args, cache: Path) -> dict:
    sets = {}
    if args.real_set == "sku110k":
        images = load_sku110k(cache, limit=args.limit)
        sets["real-sku110k"] = {
            "images": [{"id": im.image_id, "image": im.image, "boxes": im.boxes} for im in images],
            "provenance": provenance(images),
            "full_annotation": True,
            "label": "real shelf, fully annotated, NON-COMMERCIAL (research evaluation only)",
        }
    elif args.real_set == "datto":
        images = load_datto_sample(cache, limit=args.limit)
        sets["real-datto"] = {
            "images": [{"id": im.image_id, "image": im.image, "boxes": im.boxes} for im in images],
            "provenance": provenance(images),
            "full_annotation": False,
            "label": "real shelf, CC-BY-4.0, 60 annotated SKUs per image (partial annotation)",
        }
    if not args.no_synthetic:
        scenes = [generate_scene(seed=500 + i, width=1280, height=720) for i in range(args.synthetic)]
        entries = []
        for index, scene in enumerate(scenes):
            boxes = [(a["bbox"][0], a["bbox"][1], a["bbox"][0] + a["bbox"][2],
                      a["bbox"][1] + a["bbox"][3]) for a in scene.coco()["annotations"]]
            entries.append({"id": f"syn-{index}", "image": scene.image, "boxes": boxes})
        sets["synthetic"] = {
            "images": entries,
            "provenance": {"source": "synthetic", "licence": "project-generated", "images": len(scenes)},
            "full_annotation": True,
            "label": "rendered scenes, exact ground truth",
        }
    return sets


def evaluate_model(detector, images: list[dict], full_annotation: bool) -> dict:
    preds, gts, truth_counts, pred_counts = {}, {}, {}, {}
    latencies = []
    for item in images:
        start = time.perf_counter()
        detections = detector.predict(item["image"])
        latencies.append((time.perf_counter() - start) * 1000)
        preds[item["id"]] = detections
        gts[item["id"]] = [GroundTruth(box, "product") for box in item["boxes"]]
        truth_counts[item["id"]] = {"product": len(item["boxes"])}
        pred_counts[item["id"]] = {"product": len(detections)}

    result = {
        "latency_ms": {
            "p50": round(statistics.median(latencies), 1),
            "p95": round(sorted(latencies)[max(0, int(0.95 * len(latencies)) - 1)], 1),
            "max": round(max(latencies), 1),
        },
        "detections_per_image": round(statistics.mean(len(v) for v in preds.values()), 1),
        "annotated_boxes_per_image": round(statistics.mean(len(v) for v in gts.values()), 1),
        "count_ratio": None,
        "recall_of_annotated": None,
        "precision_at_threshold": None,
        "mAP50": None,
        "mAP50_95": None,
    }
    annotated = sum(len(v) for v in gts.values())
    predicted = sum(len(v) for v in preds.values())
    if annotated:
        result["count_ratio"] = round(predicted / annotated, 2)
    metrics = evaluate_detection(preds, gts, classes=("product",), score_threshold=SCORE_THRESHOLD)
    result["recall_of_annotated"] = round(metrics["recall_at_threshold"], 3)
    if full_annotation:
        result["mAP50"] = round(metrics["mAP50"], 3)
        result["mAP50_95"] = round(metrics["mAP50_95"], 3)
        result["precision_at_threshold"] = round(metrics["precision_at_threshold"], 3)
        result["f1"] = round(metrics["micro_f1"], 3)
        result["counting"] = {key: (round(value, 3) if isinstance(value, float) else value)
                              for key, value in count_metrics(truth_counts, pred_counts).items()}
    return result


def render_samples(detector, images: list[dict], out_dir: Path, tag: str, limit: int = 2) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for item in images[:limit]:
        detections = detector.predict(item["image"])
        observation = {
            "observation_id": item["id"],
            "model": {"name": getattr(detector, "name", tag)},
            "detections": [{"box": list(d.box), "score": d.score, "label": d.label} for d in detections],
            "counting": {"state": "measured", "counts": {"product": len(detections)}},
        }
        target = out_dir / f"{tag}_{item['id']}.jpg"
        render_overlay(item["image"], observation, target)
        paths.append(target.name)
    return paths


def render_summary(results: dict) -> str:
    lines = [
        "# Pretrained retail model benchmark",
        "",
        f"Generated: {results['generated_at']}",
        f"Machine: {results['machine']['platform']}, {results['machine']['cpus']} CPUs, "
        f"python {results['machine']['python']}, torch {results['machine'].get('torch', 'n/a')}",
        "",
        "Data sets are reported separately and never pooled. Non-commercial sets are marked.",
        "",
    ]
    for set_name, payload in results["sets"].items():
        lines += [f"## {set_name}", "", payload["label"], ""]
        prov = payload["provenance"]
        lines += [f"- licence: `{prov.get('licence')}`",
                  f"- attribution: {prov.get('attribution')}",
                  f"- images: {prov.get('images')}, annotated boxes: {prov.get('boxes')}",
                  f"- source: {prov.get('pack_url')}",
                  f"- sha256: `{str(prov.get('pack_sha256'))[:16]}…`", ""]
        header = "| Model | detections/img | boxes/img | count ratio | recall@0.3 | mAP50 | mAP50-95 | precision | p50 ms |"
        lines += [header, "|---|---|---|---|---|---|---|---|---|"]
        for model_name, entry in payload["models"].items():
            def fmt(value, digits=2):
                return "—" if value is None else f"{value:.{digits}f}"
            lines.append(
                f"| {model_name} | {entry['detections_per_image']} | {entry['annotated_boxes_per_image']} | "
                f"{fmt(entry['count_ratio'])} | {fmt(entry['recall_of_annotated'], 3)} | {fmt(entry['mAP50'], 3)} | "
                f"{fmt(entry['mAP50_95'], 3)} | {fmt(entry['precision_at_threshold'], 3)} | {entry['latency_ms']['p50']} |"
            )
        if not payload["full_annotation"]:
            lines += ["", "Precision and AP are omitted: this pack annotates a fixed subset of products, "
                          "so unmatched correct detections would be scored as false positives."]
        lines.append("")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--real-set", choices=["sku110k", "datto"], default="datto")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--synthetic", type=int, default=8)
    parser.add_argument("--no-synthetic", action="store_true")
    parser.add_argument("--models", default="detr,grounding,yolox,empty")
    parser.add_argument("--cache", default=".cache")
    parser.add_argument("--out", default="artifacts/pretrained-retail")
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args(argv)

    cache = Path(args.cache)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    models = build_models([name.strip() for name in args.models.split(",") if name.strip()], cache)
    sets = load_sets(args, cache)

    import torch

    results = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "machine": {
            "platform": platform.platform(),
            "cpus": os.cpu_count(),
            "python": platform.python_version(),
            "torch": torch.__version__,
        },
        "protocol": {
            "score_threshold": SCORE_THRESHOLD,
            "grounding_box_threshold": 0.15,
            "matching": "greedy one-to-one at IoU>=0.5, 101-point AP",
            "note": "AP is only reported on fully annotated sets",
        },
        "models": {
            name: {"licence": getattr(model, "licence", "n/a"),
                   "version": getattr(model, "version", name),
                   "weights": getattr(model, "weights_url", "")}
            for name, model in models.items()
        },
        "sets": {},
    }

    for set_name, payload in sets.items():
        print(f"\n=== {set_name}: {payload['label']} ({len(payload['images'])} images) ===", flush=True)
        entry = {"label": payload["label"], "provenance": payload["provenance"],
                 "full_annotation": payload["full_annotation"], "models": {}}
        for model_name, model in models.items():
            started = time.perf_counter()
            metrics = evaluate_model(model, payload["images"], payload["full_annotation"])
            metrics["peak_rss_mb"] = round(peak_rss_mb(), 1)
            metrics["wall_seconds"] = round(time.perf_counter() - started, 1)
            entry["models"][model_name] = metrics
            print(f"  {model_name:<22} det/img={metrics['detections_per_image']:<7} "
                  f"recall={metrics['recall_of_annotated']} mAP50={metrics['mAP50']} "
                  f"p50={metrics['latency_ms']['p50']} ms", flush=True)
            if args.render:
                entry.setdefault("overlays", {})[model_name] = render_samples(
                    model, payload["images"], out_dir / "overlays", model_name)
        results["sets"][set_name] = entry

    (out_dir / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    summary = render_summary(results)
    (out_dir / "summary.md").write_text(summary, encoding="utf-8")
    print("\n" + summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

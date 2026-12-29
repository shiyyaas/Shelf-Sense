#!/usr/bin/env python3
"""Fair retail-trained YOLO versus DETR comparison (R22, tracks A and C).

The earlier comparison in R16 pitted a retail-trained DETR against a COCO-trained
YOLOX, so it measured training domain, not architecture. This harness fixes that by
comparing checkpoints that were all fine-tuned on the same dataset (SKU-110K):

    yolo11n / yolo11s   Ultralytics YOLO11, ONNX export, 640x640, one class
    detr                DETR-R50, transformers, 800 short side, one class + background
    yolos               YOLOS-tiny, transformers, 512/1333, one class
    dfine               D-FINE XL, transformers, 1024x1024, one class

Rules that make the comparison fair rather than convenient:

- Same images: one SKU-110K validation shard for choosing the confidence threshold,
  a disjoint test shard for everything reported. No tuning on test.
- Same metric code: `shelfsense.evaluation.detection` for AP and P/R/F1, so no model
  gets its own scoring convention.
- Same threshold policy: every model is asked for its candidates down to 0.05 and the
  harness applies thresholds itself. A model is never penalised for an unlucky default.
- Same hardware and thread count, batch 1, at least 30 timed repetitions.
- Each model runs in its own process, so peak memory is per model, not cumulative.

Reported per model: AP, precision/recall/F1, counting error, duplicate rate, recall by
product size, cap saturation, latency, peak RSS, parameter count, licence and the exact
input resolution it ran at. Non-commercial data is research evaluation only.
"""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from shelfsense.evaluation.audit import (  # noqa: E402
    annotation_audit,
    duplicate_rate,
    prediction_self_consistency,
    recall_by_size,
    saturation,
)
from shelfsense.evaluation.counting import count_metrics  # noqa: E402
from shelfsense.evaluation.detection import GroundTruth, box_iou, evaluate_detection  # noqa: E402

THRESHOLDS = (0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7)
FLOOR = 0.05
REPEATS = 3

MODEL_SPECS = {
    "yolo11n": {
        "file": "sku110k-yolo11-n640.onnx", "variant": "n",
        "licence": "model card: 'other'; SKU-110K-derived, research use only",
        "trains_on": "SKU-110K", "family": "YOLO",
        "url": "https://huggingface.co/chistopat/sku110k-yolo11-object-detector",
    },
    "yolo11s": {
        "file": "sku110k-yolo11-s640.onnx", "variant": "s",
        "licence": "model card: 'other'; SKU-110K-derived, research use only",
        "trains_on": "SKU-110K", "family": "YOLO",
        "url": "https://huggingface.co/chistopat/sku110k-yolo11-object-detector",
    },
    "detr": {"family": "DETR", "trains_on": "SKU-110K",
             "licence": "Apache-2.0 (model card); SKU-110K-derived",
             "url": "https://huggingface.co/is36e/detr-resnet-50-sku110k"},
    "yolos": {"family": "DETR-family", "trains_on": "SKU-110K",
              "licence": "none declared (research evaluation only)",
              "url": "https://huggingface.co/Bartek7630/yolos-tiny-sku110k-refined"},
    "dfine": {"family": "DETR-family", "trains_on": "SKU-110K",
              "licence": "Apache-2.0 (model card); SKU-110K-derived",
              "url": "https://huggingface.co/benjamintli/dfine-xl_sku110k"},
}


def build(name: str, threads: int):
    spec = MODEL_SPECS[name]
    if name.startswith("yolo11"):
        from shelfsense.infer.yolo_ultra_onnx import Yolo11Sku110kDetector

        return Yolo11Sku110kDetector(ROOT / ".cache/yolo" / spec["file"], variant=spec["variant"],
                                     score_threshold=FLOOR, threads=threads)
    if name == "detr":
        from shelfsense.infer.detr_hf import DetrSku110kDetector

        return DetrSku110kDetector(min_score=FLOOR, threads=threads)
    from shelfsense.infer.hf_object_detection import dfine_sku110k, yolos_tiny_sku110k

    return (dfine_sku110k if name == "dfine" else yolos_tiny_sku110k)(min_score=FLOOR, threads=threads)


def peak_rss_mb() -> float:
    try:
        for line in Path("/proc/self/status").read_text().splitlines():
            if line.startswith("VmHWM:"):
                return round(int(line.split()[1]) / 1024, 1)
    except OSError:
        return 0.0


def rss_mb() -> float:
    try:
        for line in Path("/proc/self/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return round(int(line.split()[1]) / 1024, 1)
    except OSError:
        pass
    return 0.0


def parameter_count(detector) -> float | None:
    model = getattr(detector, "model", None)
    if model is not None:
        return round(sum(p.numel() for p in model.parameters()) / 1e6, 1)
    path = getattr(detector, "path", None)
    if path is None:
        return None
    import onnx

    graph = onnx.load(str(path), load_external_data=False).graph
    total = sum(int(__import__("numpy").prod(tensor.dims)) for tensor in graph.initializer)
    return round(total / 1e6, 1)


def onnx_opset(detector) -> int | None:
    path = getattr(detector, "path", None)
    if path is None:
        return None
    import onnx

    return int(onnx.load(str(path), load_external_data=False).opset_import[0].version)


def size_mb(detector) -> float | None:
    path = getattr(detector, "path", None)
    if path is not None:
        return round(Path(path).stat().st_size / 1e6, 1)
    model = getattr(detector, "model", None)
    if model is None:
        return None
    return round(sum(p.numel() * p.element_size() for p in model.parameters()) / 1e6, 1)


def predict_all(detector, images: list[dict]) -> tuple[dict, list[float]]:
    predictions, latencies = {}, []
    for item in images:
        start = time.perf_counter()
        predictions[item["id"]] = detector.predict(item["image"])
        latencies.append((time.perf_counter() - start) * 1000)
    return predictions, latencies


def score(predictions: dict, ground_truth: dict, threshold: float) -> dict:
    metrics = evaluate_detection(predictions, ground_truth, classes=("product",),
                                 score_threshold=threshold)
    return {
        "threshold": threshold,
        "mAP50": round(metrics["mAP50"], 3),
        "mAP50_95": round(metrics["mAP50_95"], 3),
        "precision": round(metrics["precision_at_threshold"], 3),
        "recall": round(metrics["recall_at_threshold"], 3),
        "f1": round(metrics["micro_f1"], 3),
    }


def sweep(predictions: dict, ground_truth: dict) -> list[dict]:
    return [score(predictions, ground_truth, threshold) for threshold in THRESHOLDS]


def run_single(name: str, args) -> int:
    from shelfsense.data.public_shelf import load_sku110k
    from shelfsense.visualize import render_overlay

    spec = MODEL_SPECS[name]
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    rss_before = rss_mb()
    detector = build(name, args.threads)
    rss_after = rss_mb()
    val_images = [{"id": im.image_id, "image": im.image, "boxes": im.boxes}
                  for im in load_sku110k(Path(args.cache), limit=args.val_limit, split="validation")]
    test_images = [{"id": im.image_id, "image": im.image, "boxes": im.boxes}
                   for im in load_sku110k(Path(args.cache), limit=args.test_limit, split="test")]

    val_gt = {item["id"]: [GroundTruth(box, "product") for box in item["boxes"]] for item in val_images}
    test_gt = {item["id"]: [GroundTruth(box, "product") for box in item["boxes"]] for item in test_images}

    val_pred, _ = predict_all(detector, val_images)
    val_sweep = sweep(val_pred, val_gt)
    chosen = max(val_sweep, key=lambda row: (row["f1"], row["mAP50"]))
    threshold = chosen["threshold"]

    test_pred, latencies = predict_all(detector, test_images)
    for _ in range(REPEATS - 1):
        _, extra = predict_all(detector, test_images)
        latencies.extend(extra)

    reported = score(test_pred, test_gt, threshold)
    truth_counts = {item["id"]: {"product": len(item["boxes"])} for item in test_images}
    pred_counts = {image_id: {"product": sum(1 for d in dets if d.score >= threshold)}
                   for image_id, dets in test_pred.items()}

    duplicates, sizes, per_image_recall = {}, {}, {}
    for item in test_images:
        preds = test_pred[item["id"]]
        gts = test_gt[item["id"]]
        duplicates[item["id"]] = duplicate_rate(preds, gts, score_threshold=threshold)
        area = float(item["image"].shape[0] * item["image"].shape[1])
        sizes[item["id"]] = recall_by_size(preds, gts, area, score_threshold=threshold)
        matched = sum(1 for truth in gts
                      if any(p.score >= threshold and box_iou(p.box, truth.box) >= 0.5 for p in preds))
        per_image_recall[item["id"]] = round(matched / max(len(gts), 1), 3)

    aggregate_duplicates = {
        "mean_predictions_per_matched": round(statistics.mean(
            d["mean_predictions_per_matched"] for d in duplicates.values()
            if d["mean_predictions_per_matched"] == d["mean_predictions_per_matched"]), 3),
        "duplicate_rate": round(statistics.mean(
            d["duplicate_rate"] for d in duplicates.values()
            if d["duplicate_rate"] == d["duplicate_rate"]), 3),
    }
    size_totals: dict[str, dict[str, int]] = {}
    for entry in sizes.values():
        for bucket, values in entry.items():
            slot = size_totals.setdefault(bucket, {"labelled": 0, "found": 0})
            slot["labelled"] += values["labelled"]
            slot["found"] += values["found"]
    size_recall = {bucket: {"labelled": v["labelled"],
                            "recall": round(v["found"] / max(v["labelled"], 1), 3)}
                   for bucket, v in size_totals.items()}

    worst = min(per_image_recall, key=per_image_recall.get)
    overlays = []
    for item in test_images:
        if item["id"] not in (worst, test_images[0]["id"]):
            continue
        detections = [d for d in test_pred[item["id"]] if d.score >= threshold]
        target = out_dir / f"{name}_{item['id']}.jpg"
        render_overlay(item["image"], {
            "observation_id": item["id"],
            "model": {"name": detector.name},
            "detections": [{"box": list(d.box), "score": d.score, "label": d.label} for d in detections],
            "counting": {"state": "measured", "counts": {"product": len(detections)}},
        }, target)
        overlays.append({"image": target.name, "image_id": item["id"],
                         "annotated": len(item["boxes"]), "predicted": len(detections),
                         "recall": per_image_recall[item["id"]]})

    payload = {
        "model": name,
        "family": spec["family"],
        "licence": spec["licence"],
        "trains_on": spec["trains_on"],
        "weights_url": spec["url"],
        "weights_sha256": getattr(detector, "sha256", None),
        "input_size": getattr(detector, "input_size", None),
        "params_m": parameter_count(detector),
        "size_mb": size_mb(detector),
        "val": {"images": len(val_images), "sweep": val_sweep, "chosen": chosen},
        "test": {
            "images": len(test_images),
            "annotated_products": sum(len(item["boxes"]) for item in test_images),
            "metrics": reported,
            "detections_per_image": round(statistics.mean(
                sum(1 for d in dets if d.score >= threshold) for dets in test_pred.values()), 1),
            "annotated_per_image": round(statistics.mean(len(item["boxes"]) for item in test_images), 1),
            "counting": count_metrics(truth_counts, pred_counts),
            "duplicates": aggregate_duplicates,
            "recall_by_size": size_recall,
            "per_image_recall": per_image_recall,
            "saturation": saturation(
                [sum(1 for d in dets if d.score >= threshold) for dets in test_pred.values()],
                getattr(detector, "max_detections", 300)),
            "annotation_audit": annotation_audit(
                [g for gts in test_gt.values() for g in gts],
                float(sum(i["image"].shape[0] * i["image"].shape[1] for i in test_images))),
        },
        "latency_ms": {
            "p50": round(statistics.median(latencies), 1),
            "p95": round(sorted(latencies)[max(0, int(0.95 * len(latencies)) - 1)], 1),
            "repetitions": len(latencies),
            "throughput_img_s": round(1000 / statistics.median(latencies), 2),
        },
        "memory_mb": {"model_only": round(rss_after - rss_before, 1),
                      "process_peak": peak_rss_mb(),
                      "process_after_load": rss_after},
        "onnx_opset": onnx_opset(detector),
        "machine": {"cpus": __import__("os").cpu_count(), "threads": args.threads,
                    "python": platform.python_version(), "platform": platform.platform()},
        "overlays": overlays,
    }
    (out_dir / f"model-{name}.json").write_text(json.dumps(payload, indent=2))
    print(f"{name}: mAP50 {reported['mAP50']} recall {reported['recall']} "
          f"p50 {payload['latency_ms']['p50']} ms thr {threshold}")
    return 0


def annotation_audit_report(args) -> int:
    """Quantify how completely each evaluation set is annotated, before any metrics.

    SKU-110K labels every visible product, so precision and AP are defined there. The
    CC-BY-4.0 pack labels a fixed number of products per image, so it can only support
    recall of the labelled products and duplicate analysis.
    """
    from shelfsense.data.public_shelf import load_datto_sample, load_sku110k

    report = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "sets": {}}
    for name, loader, kwargs in (
        ("sku110k-validation", load_sku110k, {"split": "validation", "limit": args.val_limit}),
        ("sku110k-test", load_sku110k, {"split": "test", "limit": args.test_limit}),
        ("datto-ccby", load_datto_sample, {"limit": args.test_limit}),
    ):
        images = loader(Path(args.cache), **kwargs)
        per_image = []
        for image in images:
            area = float(image.image.shape[0] * image.image.shape[1])
            truths = [GroundTruth(box, "product") for box in image.boxes]
            entry = annotation_audit(truths, area)
            entry["image_id"] = image.image_id
            per_image.append(entry)
        report["sets"][name] = {
            "images": len(images),
            "products_per_image_mean": round(statistics.mean(p["labelled_products"] for p in per_image), 1),
            "labelled_area_fraction_mean": round(statistics.mean(
                p["labelled_area_fraction"] for p in per_image), 4),
            "fully_annotated": name.startswith("sku110k"),
            "licence": images[0].licence,
            "per_image": per_image,
        }
    out = Path(args.out) / "annotation-audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2))
    for name, entry in report["sets"].items():
        print(f"{name}: {entry['images']} images, {entry['products_per_image_mean']} labelled/image, "
              f"{entry['labelled_area_fraction_mean'] * 100:.1f}% of image area labelled, "
              f"fully annotated={entry['fully_annotated']}")
    return 0


def _collect(entries: list[dict]) -> dict:
    keys = {key for entry in entries for key in entry}
    return {key: [entry[key] for entry in entries if isinstance(entry.get(key), (int, float))] for key in keys}


def cross_store(args) -> int:
    """Run the same checkpoints on a different retailer's shelves (CC-BY-4.0 pack).

    The pack labels 60 products per image and leaves the rest unlabelled, so precision,
    AP and count error are not defined here. What is defined, on identical ground truth
    for every model: recall of the labelled products, how many boxes land on one labelled
    product (duplicate rate), and how many boxes are emitted per labelled product. Those
    three separate "detects the product" from "fires repeatedly on it", which the raw
    prediction-to-label ratio in R16 could not.
    """
    from shelfsense.data.public_shelf import load_datto_sample
    from shelfsense.visualize import render_overlay

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    images = [{"id": im.image_id, "image": im.image, "boxes": im.boxes}
              for im in load_datto_sample(Path(args.cache), limit=args.test_limit)]
    ground_truth = {item["id"]: [GroundTruth(box, "product") for box in item["boxes"]] for item in images}
    report = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "set": "datto-cc-by-4.0", "images": len(images),
              "note": ("labels cover a fixed 60 products per image (about 10% of shelf area), "
                       "so recall is of the labelled products only and precision is not defined"),
              "models": {}}

    for name in args.models.split(","):
        chosen_path = out_dir / f"model-{name}.json"
        threshold = 0.3
        if chosen_path.exists():
            threshold = json.loads(chosen_path.read_text())["val"]["chosen"]["threshold"]
        detector = build(name, args.threads)
        predictions, latencies = predict_all(detector, images)

        per_image_recall, duplicates = {}, {}
        for item in images:
            preds = predictions[item["id"]]
            gts = ground_truth[item["id"]]
            matched = sum(1 for truth in gts
                          if any(p.score >= threshold and box_iou(p.box, truth.box) >= 0.5 for p in preds))
            per_image_recall[item["id"]] = round(matched / max(len(gts), 1), 3)
            duplicates[item["id"]] = duplicate_rate(preds, gts, score_threshold=threshold)

        detections = [sum(1 for d in preds if d.score >= threshold) for preds in predictions.values()]
        labelled = sum(len(item["boxes"]) for item in images)
        report["models"][name] = {
            "threshold": threshold,
            "recall_of_labelled": round(statistics.mean(per_image_recall.values()), 3),
            "predictions_per_labelled_product": round(sum(detections) / max(labelled, 1), 2),
            "predictions_per_matched_product": round(statistics.mean(
                d["mean_predictions_per_matched"] for d in duplicates.values()
                if d["mean_predictions_per_matched"] == d["mean_predictions_per_matched"]), 3),
            "duplicate_rate": round(statistics.mean(
                d["duplicate_rate"] for d in duplicates.values()
                if d["duplicate_rate"] == d["duplicate_rate"]), 3),
            "detections_per_image": round(statistics.mean(detections), 1),
            "latency_ms_p50": round(statistics.median(latencies), 1),
            "per_image_recall": per_image_recall,
            "self_consistency": {
                key: round(statistics.mean(v), 3) for key, v in _collect([
                    prediction_self_consistency(predictions[item["id"]], float(
                        item["image"].shape[0] * item["image"].shape[1]), score_threshold=threshold)
                    for item in images]).items()
            },
        }
        for item in images[:1]:
            dets = [d for d in predictions[item["id"]] if d.score >= threshold]
            render_overlay(item["image"], {
                "observation_id": item["id"],
                "model": {"name": detector.name},
                "detections": [{"box": list(d.box), "score": d.score, "label": d.label} for d in dets],
                "counting": {"state": "measured", "counts": {"product": len(dets)}},
            }, out_dir / f"cross-store_{name}_{item['id']}.jpg")
        print(f"{name}: cross-store recall {report['models'][name]['recall_of_labelled']}, "
              f"{report['models'][name]['predictions_per_labelled_product']} boxes per labelled product")

    (out_dir / "cross-store.json").write_text(json.dumps(report, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", default=",".join(MODEL_SPECS))
    parser.add_argument("--val-limit", type=int, default=8)
    parser.add_argument("--test-limit", type=int, default=12)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--cache", default=str(ROOT / ".cache/public"))
    parser.add_argument("--out", default=str(ROOT / "artifacts/yolo-vs-detr"))
    parser.add_argument("--single", default=None, help="run one model in this process")
    parser.add_argument("--cross-store", action="store_true",
                        help="evaluate on the CC-BY-4.0 pack from a different retailer")
    parser.add_argument("--annotation-audit", action="store_true",
                        help="audit label completeness of every evaluation set and exit")
    args = parser.parse_args(argv)

    if args.annotation_audit:
        return annotation_audit_report(args)
    if args.cross_store:
        return cross_store(args)
    if args.single:
        return run_single(args.single, args)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in args.models.split(","):
        completed = subprocess.run(
            [sys.executable, __file__, "--single", name, "--val-limit", str(args.val_limit),
             "--test-limit", str(args.test_limit), "--threads", str(args.threads),
             "--cache", args.cache, "--out", str(out_dir)],
            cwd=ROOT)
        if completed.returncode != 0:
            print(f"{name}: FAILED (exit {completed.returncode})")

    results = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "protocol": {
            "selection": "confidence threshold chosen on the SKU-110K validation shard by F1",
            "reporting": "all accuracy and counting numbers from the disjoint SKU-110K test shard",
            "thresholds": list(THRESHOLDS), "repeats": REPEATS, "threads": args.threads,
            "data": "SKU-110K, CC-BY-NC, research evaluation only",
        },
        "models": {},
    }
    for path in sorted(out_dir.glob("model-*.json")):
        payload = json.loads(path.read_text())
        results["models"][payload["model"]] = payload
    (out_dir / "results.json").write_text(json.dumps(results, indent=2))
    (out_dir / "summary.md").write_text(render_summary(results))
    print(f"wrote {out_dir/'summary.md'}")
    return 0


def render_summary(results: dict) -> str:
    lines = [
        "# YOLO versus DETR on identical retail data (R22)",
        "",
        f"Generated: {results['generated_at']}",
        "",
        "Every checkpoint below was fine-tuned on SKU-110K, so the comparison isolates",
        "architecture and not training domain. Thresholds were chosen on the validation",
        "shard; every number in the second table comes from the disjoint test shard.",
        "",
        "## Operating point chosen on validation",
        "",
        "| Model | Family | Threshold | val F1 | val mAP50 |",
        "|---|---|---|---|---|",
    ]
    for name, model in results["models"].items():
        chosen = model["val"]["chosen"]
        lines.append(f"| {name} | {model['family']} | {chosen['threshold']} | {chosen['f1']} | {chosen['mAP50']} |")

    lines += [
        "",
        "## Test results",
        "",
        "| Model | mAP50 | mAP50-95 | Precision | Recall | F1 | Det/img | Annot/img | Count ratio | Count MAE | p50 ms | Model RSS MB | Params M |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for name, model in results["models"].items():
        test = model["test"]
        metrics = test["metrics"]
        ratio = round(test["detections_per_image"] / max(test["annotated_per_image"], 1e-9), 2)
        lines.append(
            f"| {name} | {metrics['mAP50']} | {metrics['mAP50_95']} | {metrics['precision']} | "
            f"{metrics['recall']} | {metrics['f1']} | {test['detections_per_image']} | "
            f"{test['annotated_per_image']} | {ratio} | {test['counting'].get('mae')} | "
            f"{model['latency_ms']['p50']} | {model['memory_mb']['model_only']} | {model['params_m']} |")

    lines += [
        "",
        "## Duplicate detections and cap saturation",
        "",
        "| Model | Predictions per matched product | Duplicate rate | Images at detection cap |",
        "|---|---|---|---|",
    ]
    for name, model in results["models"].items():
        dup = model["test"]["duplicates"]
        sat = model["test"]["saturation"]
        lines.append(f"| {name} | {dup['mean_predictions_per_matched']} | {dup['duplicate_rate']} | "
                     f"{sat['images_at_cap']}/{sat['images']} |")

    lines += ["", "## Recall by product size (share of image area)", "",
              "| Model | tiny | small | medium | large |", "|---|---|---|---|---|"]
    for name, model in results["models"].items():
        sizes = model["test"]["recall_by_size"]
        cells = [f"{sizes.get(b, {}).get('recall', '—')} ({sizes.get(b, {}).get('labelled', 0)})"
                 for b in ("tiny", "small", "medium", "large")]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")

    lines += ["", "## Deployment", "",
              "| Model | Input resolution | Weights MB | Licence |", "|---|---|---|---|"]
    for name, model in results["models"].items():
        lines.append(f"| {name} | {model['input_size']} | {model['size_mb']} | {model['licence']} |")
    lines += ["", "Data: SKU-110K (CC-BY-NC). Research evaluation only; not a deployment claim.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())

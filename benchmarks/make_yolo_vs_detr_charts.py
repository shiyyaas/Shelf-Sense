#!/usr/bin/env python3
"""Render the R22 comparison charts as SVG from `results.json`.

Every value plotted is read from the results file produced by
`benchmarks/run_yolo_vs_detr.py`; nothing is typed in by hand, so a chart cannot
disagree with the tables in the study.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmarks.make_charts import _bar_chart  # noqa: E402

ASSETS = ROOT / "docs/research/assets/22-yolo-vs-detr"


def main() -> int:
    results = json.loads((ROOT / "artifacts/yolo-vs-detr/results.json").read_text())
    models = results["models"]
    ASSETS.mkdir(parents=True, exist_ok=True)

    order = sorted(models, key=lambda name: -models[name]["test"]["metrics"]["mAP50"])

    charts = {
        "accuracy.svg": _bar_chart(
            "Detection accuracy on held-out SKU-110K (higher is better)",
            [(name, models[name]["test"]["metrics"]["mAP50"],
              models[name]["test"]["metrics"]["mAP50_95"]) for name in order],
            "", 1.0),
        "precision-recall.svg": _bar_chart(
            "Precision and recall at the validation-chosen threshold",
            [(name, models[name]["test"]["metrics"]["precision"],
              models[name]["test"]["metrics"]["recall"]) for name in order],
            "", 1.0),
        "latency.svg": _bar_chart(
            "CPU latency per image, 4 threads, batch 1 (lower is better)",
            [(name, models[name]["latency_ms"]["p50"], models[name]["latency_ms"]["p95"])
             for name in sorted(models, key=lambda n: models[n]["latency_ms"]["p50"])],
            "ms", max(models[name]["latency_ms"]["p95"] for name in models)),
        "count-error.svg": _bar_chart(
            "Product count error per image (mean absolute error, products)",
            [(name, models[name]["test"]["counting"]["mae"],
              models[name]["test"]["counting"]["wape"] * 100)
             for name in sorted(models, key=lambda n: models[n]["test"]["counting"]["mae"])],
            "", max(models[name]["test"]["counting"]["mae"] for name in models)),
    }
    for filename, svg in charts.items():
        (ASSETS / filename).write_text(svg)
        print(f"wrote {ASSETS / filename}")

    cross = ROOT / "artifacts/yolo-vs-detr/cross-store.json"
    if cross.exists():
        payload = json.loads(cross.read_text())["models"]
        names = sorted(payload, key=lambda n: -payload[n]["recall_of_labelled"])
        (ASSETS / "cross-store.svg").write_text(_bar_chart(
            "Different retailer (CC-BY-4.0): recall of labelled products, and boxes per labelled product",
            [(name, payload[name]["recall_of_labelled"],
              payload[name]["duplicate_rate"]) for name in names],
            "", 1.0))
        print(f"wrote {ASSETS / 'cross-store.svg'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Compare CPU inference runtimes on the same ONNX weights.

Serving decision ADR-001 chose ONNX Runtime. This checks whether OpenVINO, the
other Apache-2.0 CPU runtime, is meaningfully faster on the same graph before the
choice is frozen into the application.

Both runtimes execute the same `yolox_s.onnx`; the decoded outputs are compared so
that a speed difference cannot come from a different model.
"""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from shelfsense.data.synthetic import generate_scene  # noqa: E402
from shelfsense.infer.yolox_onnx import letterbox  # noqa: E402


def time_call(fn, warmup: int, repeats: int) -> dict:
    for _ in range(warmup):
        fn()
    samples = []
    for _ in range(repeats):
        started = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - started) * 1000)
    samples.sort()
    return {
        "p50": round(statistics.median(samples), 1),
        "p95": round(samples[max(0, int(0.95 * len(samples)) - 1)], 1),
        "min": round(samples[0], 1),
        "repeats": repeats,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", default=".cache/yolox_s.onnx")
    parser.add_argument("--input-size", type=int, default=640)
    parser.add_argument("--warmup", type=int, default=3)
    parser.add_argument("--repeats", type=int, default=15)
    parser.add_argument("--out", default="artifacts/runtime-comparison")
    args = parser.parse_args(argv)

    weights = Path(args.weights)
    if not weights.exists():
        raise SystemExit(f"missing weights: {weights}")
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    import onnxruntime as ort

    session = ort.InferenceSession(str(weights), providers=["CPUExecutionProvider"])
    input_name = session.get_inputs()[0].name

    import openvino as ov

    core = ov.Core()
    model = core.read_model(str(weights))
    compiled = core.compile_model(model, "CPU")
    ov_input = compiled.input(0)

    scene = generate_scene(seed=4242, width=1280, height=720)
    padded, _ratio, _dw, _dh = letterbox(scene.image, args.input_size)
    tensor = np.transpose(padded.astype(np.float32) / 255.0, (2, 0, 1))[None, ...]

    ort_out = session.run(None, {input_name: tensor})[0]
    ov_out = np.asarray(compiled([tensor])[ov_output_index(compiled)])

    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "machine": {"platform": platform.platform(), "cpus": __import__("os").cpu_count()},
        "weights": {"path": str(weights), "input_size": args.input_size},
        "runtimes": {
            "onnxruntime": {"version": ort.__version__,
                            "latency_ms": time_call(lambda: session.run(None, {input_name: tensor}),
                                                    args.warmup, args.repeats)},
            "openvino": {"version": ov.__version__,
                         "latency_ms": time_call(lambda: compiled([tensor]), args.warmup, args.repeats)},
        },
        "output_agreement": {
            "shape_onnxruntime": list(ort_out.shape),
            "shape_openvino": list(ov_out.shape),
            "max_abs_output": round(float(np.max(np.abs(ort_out))), 3),
            "mean_abs_diff": round(float(np.mean(np.abs(ort_out - ov_out.reshape(ort_out.shape)))), 6),
            "p99_9_abs_diff": round(float(np.percentile(np.abs(ort_out - ov_out.reshape(ort_out.shape)), 99.9)), 4),
            "max_abs_diff": round(float(np.max(np.abs(ort_out - ov_out.reshape(ort_out.shape)))), 4),
            "note": "detection-level equivalence was not demonstrated: COCO weights return no "
                    "detections on shelf imagery (R14), so there is nothing to compare",
        },
    }
    ort_p50 = result["runtimes"]["onnxruntime"]["latency_ms"]["p50"]
    ov_p50 = result["runtimes"]["openvino"]["latency_ms"]["p50"]
    result["speedup_openvino_vs_onnxruntime"] = round(ort_p50 / ov_p50, 2) if ov_p50 else None

    (out_dir / "results.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1))
    return 0


def ov_output_index(compiled):
    return compiled.output(0)


if __name__ == "__main__":
    raise SystemExit(main())

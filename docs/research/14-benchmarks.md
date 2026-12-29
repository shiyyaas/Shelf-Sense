# R14 — Measured CPU benchmarks and domain shift

**Status:** complete for CPU inference and synthetic pipeline validation; fine-tuned accuracy still blocked
**Date:** 2026-12-29
**Work package:** R04 (measured half), R05 and R06 (pipeline validation)
**Track:** A
**Depends on:** R03, R04, R13
**Related:** [04-detector-selection.md](04-detector-selection.md), [05-counting.md](05-counting.md), [06-shelf-arrangement.md](06-shelf-arrangement.md), [15-prototype.md](15-prototype.md)

## 1. Question

What does a licence-clean detector actually cost and produce on this hardware, and does the counting and slot machinery behave correctly when it is wired to a real model?

## 2. Prior work and repository context

R04 chose an Apache-2.0 default family on licence grounds without any ShelfSense measurement. R05 and R06 wrote contracts that had never been executed. This study supplies the first measured numbers: latency, footprint, detection behaviour on rendered shelves, and end-to-end counting and slot accuracy.

## 3. Search method

No new searching. Weights were taken from the pinned YOLOX release (E23) and verified by SHA-256 in CI before use.

## 4. Evidence and quality

| Item | Value |
|---|---|
| Data | 20 synthetic scenes (1,280×720), conditions plain, glare, blur, noise, dense; seed 2026 |
| Ground truth | exact, generated with the scene (boxes, slot states, planogram) |
| Runner | GitHub Actions `ubuntu-latest`, 4 vCPU, Python 3.12.16, onnxruntime 1.32 CPU |
| Weights | `yolox_tiny.onnx` 20.2 MB `427cc366…`, `yolox_s.onnx` 35.9 MB `c5c2d13e…` |
| Run | workflow `benchmark-cpu`, run 52508252516, artifact `benchmark-cpu-results` |

Raw files: [results.json](assets/benchmark-cpu/results.json), [summary.md](assets/benchmark-cpu/summary.md).

**Every number below is synthetic.** It measures pipeline behaviour and transfer, not retail accuracy.

## 5. Results

### 5.1 Latency and footprint

![Inference latency per frame on 4 vCPU](assets/benchmark-cpu/latency.svg)

| Detector | cold ms | p50 ms | p95 ms | peak RSS MiB |
|---|---|---|---|---|
| empty (baseline) | 0.0 | 0.0 | 0.0 | 242.5 |
| colour-blob-baseline | 342.0 | 449.3 | 825.0 | 264.8 |
| yolox-onnx-416 | 27.5 | **26.4** | 31.0 | 271.1 |
| yolox-onnx-640 | 96.4 | **85.0** | 94.4 | 357.1 |

Three things follow, and one of them was a surprise:

- A 640-px detector runs at **85 ms p50** on four CPU cores. The plan's provisional budget of p95 ≤ 5 s per shelf image has roughly 50× headroom, so CPU-only inference is viable for single-image analysis (Q06).
- **Latency is not reproducible to two significant figures on a shared runner.** A second run of the same commit measured 178.8 ms p50 for the same 640-px model, 2.1× the first. Pipeline metrics were bit-identical across the two runs; only timing moved. Treat the latency numbers as an order of magnitude (tens to a couple of hundred milliseconds per frame), not as a device specification.
- Model size barely moves memory: 20 MB vs 36 MB of weights costs about 86 MiB of peak RSS, and the whole process stays under 400 MiB.
- **The classical baseline is the slowest component** (449 ms p50). Iterative connected-component labelling in numpy is not cheap. "Cheap fallback" assumptions are worth measuring rather than assuming.

### 5.2 Detection on rendered shelves: the domain-shift result

| Detector | mAP50 | precision | recall | macro F1 |
|---|---|---|---|---|
| empty | 0.0 | 0.0 | 0.0 | 0.0 |
| colour-blob-baseline | 0.696 | 0.934 | 0.709 | 0.803 |
| yolox-onnx-416 (COCO) | **0.0** | 0.0 | 0.0 | 0.0 |
| yolox-onnx-640 (COCO) | **0.0** | 0.0 | 0.0 | 0.0 |

The COCO-pretrained detectors produced **no accepted detections at all** on shelf scenes. This is not a broken adapter: the same code detects `bus` at 0.94 and `person` at 0.88 on a real street photo, and the decode is unit tested against hand-computed geometry. The zero is the finding — a general-purpose detector does not transfer to shelf merchandise, which is why every candidate has to be fine-tuned on shelf data before any accuracy claim is possible. It also matches why the public field fine-tunes rather than reuses COCO weights (R01).

The colour baseline's 0.70 mAP50 is **not** evidence that a simple method works on shelves. It works because these scenes encode class identity as a flat fill colour; it is a controlled instrument for validating counting and slot logic, and the study says so everywhere it appears.

### 5.3 Counting and slot states through the real pipeline

![Slot accuracy vs count WAPE](assets/benchmark-cpu/quality.svg)

| Detector | count MAE | WAPE | bias | slot accuracy | empty F1 | misplaced F1 |
|---|---|---|---|---|---|---|
| empty (floor) | 10.04 | 1.00 | −10.04 | 0.122 | 0.157 | 0.00 |
| colour-blob-baseline | **0.47** | **0.047** | −0.47 | **0.864** | **0.873** | **1.00** |
| yolox-onnx-416 | 10.04 | 1.00 | −10.04 | 0.122 | 0.157 | 0.00 |
| yolox-onnx-640 | 10.04 | 1.00 | −10.04 | 0.122 | 0.157 | 0.00 |

Two reference points give these numbers meaning:

- **Always-occupied** scores 0.636 slot accuracy, so a constant beats both pretrained detectors. Any future model must clear that bar to have demonstrated anything.
- **Predict-nothing** scores 0.122, which is exactly the trap the counting contract exists to prevent: a system that says "empty" everywhere looks like a 100% empty-slot recall and is useless.

Counting error is small but biased low (−0.47 per image-SKU pair, WAPE 4.7%): the baseline undercounts, consistent with merged facings where two packages touch. That is the failure mode R05 §5.3 predicted, now observed rather than assumed.

### 5.4 Frame coverage and the visibility gate

| Detector | assessable frames | measured | coverage | refused degraded | false refusals on clean |
|---|---|---|---|---|---|
| all | 19 | 15 | 0.789 | 4 | **0** |

Of 20 frames, one was fully blocked and four were deliberately blurred. The gate refused exactly those five — **zero clean frames were refused** — and refused frames carry no counts. Because a refusal is reported as coverage rather than scored as a zero count, a system cannot improve its score by refusing everything: that would drive coverage to 0, which is visible.

This is the first end-to-end demonstration of the R05 contract: no frame that failed the gate ever produced a number.

## 6. Limitations

- Synthetic only. Real shelves add packaging texture, reflections, partial occlusion by shoppers, and packaging that looks nothing like a flat colour.
- Twenty scenes is enough to validate machinery, not to estimate accuracy with useful confidence intervals. No confidence interval is reported because none would be meaningful at this sample size.
- The colour baseline's high slot scores are an artefact of the renderer, not a method result.
- Latency is measured on a shared cloud vCPU, not on the store device. Two runs of the same commit differed by 2.1× on p50, so the honest claim is "tens to a couple of hundred milliseconds per frame", plus the ~3× ratio between 416 px and 640 px. A device-specific figure needs the store hardware (Q02).
- No fine-tuned detector exists yet, so nothing here tests whether a learned model can beat the 0.636 always-occupied baseline on real shelves.

## 7. Decision

- **CPU inference is viable** for the pilot: 85 ms p50 at 640 px, under 400 MiB. GPU is needed for training, not for serving.
- **Fine-tuning is mandatory, not optional.** COCO weights produced zero detections on shelf scenes; the plan's M1/M2 experiments cannot be skipped.
- **YOLOX (Apache-2.0) is the measured default** because it is the only licence-clean family for which we have runnable, checksum-verified weights today. RT-DETR, RF-DETR and D-FINE stay in the comparison queue for the fine-tuned round.
- The visibility gate's current thresholds are accepted as provisional: 0 false refusals on 15 clean frames, 5/5 degraded frames refused.

## 8. Remaining questions

1. Does the gate's sharpness threshold of 12 generalise, or does it refuse real store photos that a human finds readable? Owner: R07 owner, first store capture.
2. How much does 640 px improve real-shelf recall over 416 px once fine-tuned? Owner: R04 owner, after the first Kaggle run.
3. Is the −0.47 undercount bias stable across conditions, or does it concentrate in the dense scenes? Owner: R05 owner, needs more scenes.

## 9. Sources

- E23 — YOLOX 0.1.1rc0 ONNX weights (Apache-2.0), checksums verified in CI.
- Workflow: `.github/workflows/benchmark-cpu.yml`; harness: `benchmarks/run_cpu_benchmark.py`; charts: `benchmarks/make_charts.py`.
- Conventions: 101-point AP, IoU 0.50→0.95, one-to-one greedy matching, score threshold 0.3.

### 5.5 Reproducibility check across two runs

| Metric | Run 52508252516 | Run 52509016006 | Verdict |
|---|---|---|---|
| Pipeline metrics (all detectors) | — | — | **bit-identical** |
| yolox_s 640 p50 | 85.0 ms | 178.8 ms | 2.1× slower |
| colour baseline p50 | 449.3 ms | 384.4 ms | 0.86× |
| Peak RSS | 357 MiB | 357 MiB | identical |

Deterministic seeds make the accuracy side reproducible; shared-runner contention makes the timing side noisy. Both facts are recorded because a latency figure quoted to three decimals would imply a precision the platform does not offer.

## 10. Reproducibility

```bash
python3 benchmarks/run_cpu_benchmark.py --scenes 20 --repeats 3 --out artifacts/benchmark-cpu
python3 benchmarks/make_charts.py artifacts/benchmark-cpu/results.json
```

CI reruns this on every push that touches `shelfsense/` or `benchmarks/` and uploads the artifact, so the committed `results.json` can be diffed against a fresh run.

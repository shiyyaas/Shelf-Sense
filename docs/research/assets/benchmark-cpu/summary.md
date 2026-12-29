# CPU benchmark results (synthetic data)

Generated: 2026-12-29T11:12:52+00:00  
Data source: **synthetic** — Rendered shelf scenes with exact ground truth. Not store imagery; results describe pipeline behaviour and domain shift, never retail performance.

Machine: Linux-7.0.0-1021-aws-x86_64-with-glibc2.43, 4 CPUs, Python 3.12.16, numpy 2.6.0

Protocol: 20 scenes, 3 warm repeats, seed 2026, conditions plain, glare, blur, noise, dense.

## Latency and footprint

| Detector | cold ms | p50 ms | p95 ms | peak RSS MiB |
|---|---|---|---|---|
| empty | 0.0 | 0.0 | 0.0 | 242.5 |
| colour-blob-baseline | 342.04 | 449.27 | 824.96 | 264.8 |
| yolox-onnx-416 | 27.48 | 26.4 | 31.0 | 271.1 |
| yolox-onnx-640 | 96.37 | 84.99 | 94.43 | 357.1 |

## Detection accuracy on synthetic scenes

| Detector | mAP50 | mAP50-95 | precision | recall | macro F1 |
|---|---|---|---|---|---|
| empty | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| colour-blob-baseline | 0.6958 | 0.618 | 0.9342 | 0.7091 | 0.8026 |
| yolox-onnx-416 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| yolox-onnx-640 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

## Counting and slot states (pipeline, same scenes)

| Detector | count MAE | WAPE | bias | slot accuracy | empty P/R/F1 | misplaced P/R/F1 |
|---|---|---|---|---|---|---|
| empty | 10.04 | 1.0 | -10.04 | 0.1224 | 0.0851/1.0/0.1569 | nan/0.0/0.0 |
| colour-blob-baseline | 0.4667 | 0.0465 | -0.4667 | 0.8639 | 0.7742/1.0/0.8727 | 1.0/1.0/1.0 |
| yolox-onnx-416 | 10.04 | 1.0 | -10.04 | 0.1224 | 0.0851/1.0/0.1569 | nan/0.0/0.0 |
| yolox-onnx-640 | 10.04 | 1.0 | -10.04 | 0.1224 | 0.0851/1.0/0.1569 | nan/0.0/0.0 |

## Frame coverage (refusal is reported, never scored as zero)

| Detector | assessable frames | measured | coverage | refused degraded | false refusals on clean |
|---|---|---|---|---|---|
| empty | 19 | 15 | 0.7895 | 4 | 0 |
| colour-blob-baseline | 19 | 15 | 0.7895 | 4 | 0 |
| yolox-onnx-416 | 19 | 15 | 0.7895 | 4 | 0 |
| yolox-onnx-640 | 19 | 15 | 0.7895 | 4 | 0 |

## Degenerate slot baselines

| Baseline | accuracy | macro F1 |
|---|---|---|
| empty / always_occupied | 0.6361 | 0.7775 |
| empty / always_empty | 0.0816 | 0.1509 |
| colour-blob-baseline / always_occupied | 0.6361 | 0.7775 |
| colour-blob-baseline / always_empty | 0.0816 | 0.1509 |
| yolox-onnx-416 / always_occupied | 0.6361 | 0.7775 |
| yolox-onnx-416 / always_empty | 0.0816 | 0.1509 |
| yolox-onnx-640 / always_occupied | 0.6361 | 0.7775 |
| yolox-onnx-640 / always_empty | 0.0816 | 0.1509 |

## Frame states

| Detector | measured frames | not assessable frames |
|---|---|---|
| empty | 15 | 5 |
| colour-blob-baseline | 15 | 5 |
| yolox-onnx-416 | 15 | 5 |
| yolox-onnx-640 | 15 | 5 |

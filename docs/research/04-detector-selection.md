# R04 — Detector selection

**Status:** partial (licence analysis complete; benchmarking blocked on a GPU runner)
**Date:** 2026-12-29
**Work package:** R04
**Track:** A (comparison design), B (measured benchmark)
**Depends on:** R03
**Related:** [PLAN.md](PLAN.md) §6.1, [03-datasets.md](03-datasets.md), decisions D03 and D05, risks K03 and K04

## 1. Question

Which detector family and scale gives the best detection trade-off within the licensing and compute constraints ShelfSense actually has — before any accuracy question is asked?

## 2. Prior work and repository context

All three repositories from [01-existing-solutions.md](01-existing-solutions.md) fine-tune Ultralytics YOLOv8 or YOLO11. The best-documented public result on dense shelves is YOLOv8s at 640 px on SKU-110K: test mAP@0.50:0.95 = 0.608, mAP@0.50 = 0.939, precision 0.910, recall 0.886, single seed, 2×T4, about 6.5 h training. That is the number any ShelfSense candidate has to be compared against, on the same split, in the same units.

## 3. Search method

Framework licences were read from GitHub repository metadata for ten detection frameworks on 2026-12-29 (`search-log.csv`, study `R04`). Published dense-detection numbers were taken from the sources already in `evidence.csv`; no new literature sweep was run in this pass, so this study is explicitly a licence-first pass rather than a complete model survey.

## 4. Evidence and quality

| ID | Framework | Licence | Maintenance signal | Label |
|---|---|---|---|---|
| E09 | Ultralytics (YOLOv8, YOLO11) | **AGPL-3.0** | very active, 64.6k stars | repository-reported |
| E10 | YOLOX | Apache-2.0 | last push 2025-06 | repository-reported |
| E11 | RT-DETR | Apache-2.0 | last push 2026-12 | repository-reported |
| E12 | RF-DETR | Apache-2.0 | last push 2026-12 | repository-reported |
| E13 | YOLOv9 | **GPL-3.0** | last push 2024-08 | repository-reported |
| E14 | YOLOv7 | **GPL-3.0** | last push 2024-08 | repository-reported |
| E15 | YOLOv6 | **GPL-3.0** | last push 2024-08 | repository-reported |
| E16 | MMDetection | Apache-2.0 | last push 2024-08 | repository-reported |
| E17 | NanoDet | Apache-2.0 | last push 2024-08 | repository-reported |
| E18 | SKU-110K paper (Soft-IoU + EM-Merger) | n/a (dataset non-commercial) | — | published |

## 5. Results

### 5.1 The licence question decides the family before accuracy does

Six of ten frameworks are copyleft. The most capable and best-documented one, Ultralytics, is **AGPL-3.0**. A dashboard that serves users over a network is the exact case AGPL was written for: if ShelfSense ships a modified Ultralytics-based pipeline as a hosted or distributed product, the source must be offered to users. For a retail product this is a commercial decision, not an engineering one, so it is escalated to the owner (Q05) rather than decided quietly in code.

Practical position, recorded as D05:

- **Default family: Apache-2.0.** YOLOX and RT-DETR are the credible detection options; RF-DETR is the most actively maintained of the three; MMDetection supplies the independent evaluator and a second model family.
- **Not used unless the owner buys a licence or accepts AGPL disclosure:** Ultralytics YOLOv8/YOLO11, YOLOv9, YOLOv7, YOLOv6.

A second licence trap sits underneath the first: weights inherit the licence of the code that produced them. Downloading Ultralytics COCO weights and fine-tuning them inside an otherwise Apache-2.0 pipeline does not make the result Apache-2.0. Any shortlisted Apache-2.0 model must therefore start from Apache-2.0-compatible pretrained weights, and that origin is recorded per run.

### 5.2 What the published evidence does and does not tell us

- The 0.608 mAP@0.50:0.95 figure is **YOLOv8s, single seed, one hardware setup, SKU-110K test split as redistributed by Ultralytics**. It is a strong reference point, not a guarantee, and it is unusable as a ShelfSense result because both the framework and the dataset are licence-incompatible with a commercial deployment.
- The SKU-110K paper's own 0.492 mAP@0.50 belongs to a 2019 architecture. Modern detectors roughly match or beat it, so it serves as a historical floor, not a target.
- Dense shelves stress detection settings that single-object benchmarks never touch: `max_det` (a default cap of 300 is below the ~700 boxes a shelf can hold, and one repository measured validation recall falling from 0.886 to 0.620 when the cap was 100), NMS IoU (0.5 beat 0.6/0.7/0.8 in that same sweep), and input size (640 vs 1024 changed almost nothing in mAP but tripled latency). These are tuning dimensions to sweep on validation, not defaults to inherit.
- Nothing in the published evidence covers SKU identity on shelves. A detection comparison alone cannot answer R04's second half; identity needs the two-stage test described in §5.3.

### 5.2b Newer candidates, checked rather than assumed

The shortlist was extended during execution because a 2024-only comparison ages badly:

| Candidate | Licence | Status |
|---|---|---|
| YOLOv12 (E24) | AGPL-3.0 | excluded for the same copyleft reason as Ultralytics |
| D-FINE (E25, ICLR 2025) | Apache-2.0 | added to the fine-tuned comparison round |
| DEIM (E26, CVPR 2025) | NOASSERTION | excluded until the licence text is read |
| RT-DETR, RF-DETR, YOLOX | Apache-2.0 | unchanged |

The pattern is worth naming: **the newest YOLO variants keep arriving under AGPL**, so "wait for a better YOLO" is not a licensing strategy. Apache-2.0 alternatives are DETR-family and YOLOX, and that is where the comparison lives.

### 5.2c What has actually been measured

[14-benchmarks.md](14-benchmarks.md) now reports CPU latency and a domain-shift result for YOLOX at 416 and 640 px: **85.0 ms p50** at 640 px, and **zero accepted detections** on rendered shelf scenes with COCO weights. The zero is the important half: it says the comparison in §5.3 cannot be run on pretrained weights at all, only on fine-tuned ones.

### 5.3 Comparison design (ready to run, once unblocked)

| Run | Model | Purpose |
|---|---|---|
| B0 | always-predict-zero / always-predict-occupied | metric floor (PLAN §6.1) |
| B1 | COCO-pretrained Apache-2.0 detector, no fine-tune | sanity check and domain-shift measurement |
| M1 | YOLOX-m fine-tuned, 640 px, `max_det` swept | primary Apache-2.0 candidate |
| M2 | RT-DETR or RF-DETR fine-tuned, 640 px | transformer comparison |
| M3 | M1 + crop classifier trained on isolated product images | identity gap measurement (R05 input) |
| R1 | Ultralytics YOLOv8s fine-tuned, 640 px | **reference only**, to anchor against the published 0.608; never shipped |

Fixed across runs: same split, same evaluator version, same `max_det` sweep on validation, same seed set, same image size, same test application. Deviations are reported, not hidden. Every row lands in `experiments.csv` with model hash, environment pin and licence.

## 6. Limitations

- No run has happened. Everything in §5.3 is a design, and this study makes **no accuracy claim** for ShelfSense or for any Apache-2.0 detector.
- The Apache-2.0 candidates are less documented on dense shelves than YOLOv8, so the risk that the default family underperforms is real and unmeasured. That risk is the point of M1–M3.
- Latency figures from a 2×T4 cloud run say nothing about a store PC; the CPU branch is untested (Q06).
- The literature sweep for newer detectors was not repeated in this pass; a 2026-era model may be missing from the shortlist.

## 7. Decision

- **D05 — default detector family is Apache-2.0** (YOLOX, RT-DETR, RF-DETR, MMDetection, NanoDet), with Ultralytics and the GPL YOLO variants excluded unless the owner overrides.
- **D03 remains blocked:** without an approved GPU runner, M1–M3 cannot run remotely and may not be reported. A CPU-only inference benchmark on pretrained public weights remains possible and is the only runnable substitute.
- Any detector claim in ShelfSense names framework, weights origin, licence, split and evaluator version. A bare mAP number is not a result.

## 8. Remaining questions

1. Does the owner buy an Ultralytics commercial licence, accept AGPL disclosure, or stay Apache-2.0? Owner: repository owner (Q05), before G3.
2. Which GPU path is approved: paid larger runner, self-hosted runner, or external training service? Owner: repository owner (D03), blocking.
3. Is a CPU-only deployment acceptable if p95 latency exceeds the 5 s proposal? Owner: repository owner (Q06), before G4.

## 9. Sources

Accessed 2026-12-29; licences read from repository metadata, nothing redistributed.

- Ultralytics. <https://github.com/ultralytics/ultralytics> — AGPL-3.0. Docs: <https://docs.ultralytics.com/guides/yolo-performance-metrics>, <https://docs.ultralytics.com/modes/benchmark>, <https://www.ultralytics.com/license>.
- Megvii. *YOLOX*. <https://github.com/Megvii-BaseDetection/YOLOX> — Apache-2.0.
- *RT-DETR*. <https://github.com/lyuwenyu/RT-DETR> — Apache-2.0.
- Roboflow. *RF-DETR*. <https://github.com/roboflow/rf-detr> — Apache-2.0.
- *MMDetection*. <https://github.com/open-mmlab/mmdetection> — Apache-2.0.
- *NanoDet*. <https://github.com/RangiLyu/nanodet> — Apache-2.0.
- *YOLOv9* <https://github.com/WongKinYiu/yolov9>, *YOLOv7* <https://github.com/WongKinYiu/yolov7>, *YOLOv6* <https://github.com/meituan/YOLOv6> — GPL-3.0.
- Goldman et al. (2019). <https://arxiv.org/abs/1904.00853>
- AbhayJuloori, *Shelf Gap Detection* (0.608 reference figure). <https://github.com/AbhayJuloori/shelf-gap-detection-yolov8-sku110k>

## 10. Reproducibility

- Extraction rows `E09`–`E18`; search row for the licence check in [search-log.csv](search-log.csv).
- The planned runs are pre-registered in [experiments.csv](experiments.csv) as `X00-PENDING` (status `blocked`) so that the blocked state is visible in the artifact rather than only in prose.
- Repeat licence checks with `curl -sS https://api.github.com/repos/<owner>/<repo>` and read the `license.spdx_id` field.

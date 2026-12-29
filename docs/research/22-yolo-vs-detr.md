# R22 — YOLO versus DETR for retail shelf detection

**Status:** executed on CPU with public checkpoints. Track B (matched fine-tuning) is
blocked on GPU access; nothing below is a fine-tuning result.
**Date:** 2026-12-29
**Protocol:** pre-registered in [22-yolo-vs-detr-plan.md](22-yolo-vs-detr-plan.md) before
any experiment ran. This study reports against it and records where it fell short.
**Related studies:** [R04](04-detector-selection.md), [R13](13-training-infrastructure.md),
[R16](16-pretrained-retail-models.md), [R20](20-feasibility-results.md),
[R21](21-final-recommendation.md)
**Decisions affected:** D05, D18. **Risks:** K16, K21.

## 1. Question

Can ShelfSense use a retail-trained YOLO model instead of DETR, preferably without
training? If adaptation is needed, which family meets the real requirements — product
detection, SKU identity, visible counting, speed, licensing, deployment effort — at the
lowest cost?

A second question is methodological and had to be settled first: R16 compared a
retail-trained DETR against a COCO-trained YOLOX. That comparison measured training
data, not architecture, so it could not answer which family is better. This study
replaces it.

## 2. Prior findings, and what this study corrects

R16 found that a retail-trained DETR-R50 (`is36e/detr-resnet-50-sku110k`) runs and
scores mAP50 0.880 in-domain, that COCO YOLOX detects nothing on shelves, and that on a
different retailer's shelves the DETR emitted 6.38 predictions per labelled product. R16
and R20 were careful to say that last number was not an over-count, because that set is
partially annotated.

This study measures the same question properly and reaches a firmer conclusion:

- The 4.4–5.9× prediction-to-label ratios on that set are **annotation gaps, not
  over-counting**. The set labels 60 products per image and covers 9.7% of the shelf
  area (Section 5.1). YOLO11 emits boxes that **never overlap each other** (0.000
  overlap share), which is what distinct products look like.
- The genuine over-counting is **DETR's duplicates**: 36% of its boxes overlap another
  box it produced, and 19% of matched products get more than one box (Section 5.6).
- R16's architectural conclusion is therefore **replaced**: with training data held
  constant, YOLO is both more accurate at counting and 7.5× faster (Section 5.2).

No measured number from R16 or R20 is rewritten. Only its interpretation changes, and
the change is recorded here rather than edited into those studies.

## 3. Method

### 3.1 Candidate screening

Search covered the Hugging Face model and dataset APIs, GitHub, model cards, and the
existing R16/R21 candidate lists, with the terms listed in the plan's search log
(`search-log.csv`). Screening required a downloadable checkpoint; undocumented or
licence-free artefacts were recorded but not scored.

| Candidate | Weights | Format | Licence stated | Verdict |
|---|---|---|---|---|
| `chistopat/sku110k-yolo11-object-detector` (n and s) | 2 checkpoints | ONNX + `.pt`, published `checksums.sha256` | "other", SKU-110K-derived | **Selected** (Track A) |
| `is36e/detr-resnet-50-sku110k` | 1 | safetensors | Apache-2.0, SKU-110K-derived | **Selected** (Track A) |
| `benjamintli/dfine-xl_sku110k` | 1 | safetensors | Apache-2.0, SKU-110K-derived | **Selected** (Track A) |
| `Bartek7630/yolos-tiny-sku110k-refined` | 1 | safetensors | none declared | Selected as a comparator, excluded from reuse |
| `jz67/localfirst-vision-yolo` | 2 | `.pt` only | AGPL-3.0 | Excluded: AGPL weights, Ultralytics runtime required |
| `hatuankiet/YOLOv12S_SKU110K` | 1 | `.pt` only | MIT (tag) | Excluded: tag contradicts Ultralytics-derived weights; needs runtime |
| `sbfisher/yolov8l-sku110k` | 1 | `.pt` only | none | Excluded: no licence, no format usable here |
| `sandi11/…Empty_space…`, `amirelrefai/shelf-gap-yolo26`, `akul-29/…Gap-Detection` | `.pt` | none | Excluded from scoring; kept as leads for the empty-space feature |

Integrity was verified rather than assumed. Both ONNX files match the publisher's
`checksums.sha256` byte for byte:

```
5810269bf9687ca93b0d4e1bc91cb83ac4311cd48d91c4f6091777721ba083c5  sku110k-yolo11-n640.onnx
e8bc019d4241cf9486c4b6aaf50d51b652b3a0d641fce1189fbba12136794cd1  sku110k-yolo11-s640.onnx
```

The adapter refuses to load a file whose hash does not match. ONNX opset is 17 for both.
Running the published ONNX export also keeps the AGPL Ultralytics runtime out of this
repository.

### 3.2 Why this comparison is fair

| Confound in R16 | How R22 removes it |
|---|---|
| Different training data (retail DETR vs COCO YOLOX) | All five checkpoints are SKU-110K fine-tunes |
| Different metrics | One evaluator for every model: `shelfsense.evaluation.detection` |
| Different thresholds | Every model returns candidates to 0.05; the harness applies the threshold |
| Tuning on the reporting set | Threshold chosen on the validation shard, reported on a disjoint test shard |
| Undisclosed resolution | Each model's effective input size is recorded in the results |
| Mixed hardware | One runner, 4 threads, batch 1, ≥30 timed repetitions, per-model process |

### 3.3 Data and the annotation audit

Two public sets, reported separately and never pooled:

- **SKU-110K** (CC-BY-NC, research only): fully annotated. Validation shard for threshold
  selection, disjoint test shard for reporting.
- **CC-BY-4.0 Polish shelf pack** (commercially usable): partially annotated. Used only
  for cross-store recall of labelled products and duplicate analysis.

The audit runs before any scoring, as the protocol requires (Section 5.1).

### 3.4 Reproducing

`benchmarks/run_yolo_vs_detr.py` with modes `--annotation-audit`, default (Track A),
`--cross-store`. Remote execution through `.github/workflows/yolo-vs-detr.yml`, which
re-verifies the checkpoint hashes, reruns the audit, the comparison and the cross-store
run, and publishes `results.json`, `summary.md` and annotated overlays as artifacts.

## 4. What was measured, and what was not

Measured: detection accuracy, precision/recall, counting error, duplicate detections,
cap saturation, recall by product size, cross-store transfer, CPU latency, peak memory,
parameter count, model size, licence status.

Not measured, and why:

- **Matched fine-tuning (Track B).** Requires GPU. No authorised remote GPU or Kaggle
  credentials are available to this environment. Nothing here is a training result.
- **SKU identity accuracy.** No available checkpoint predicts SKU classes (Section 5.7),
  so there is nothing to score.
- **Occlusion, glare and low-light slices.** These need real store imagery under those
  conditions. Synthetic scenes would test the renderer, not the model, so no numbers are
  presented for them.
- **Planogram and misplaced-product scoring.** Still blocked on slot-level ground truth
  (K14).

## 5. Results

### 5.1 Annotation audit (run before any metric)

| Set | Images | Labelled products/image | Share of image area labelled | Fully annotated |
|---|---|---|---|---|
| SKU-110K validation | 8 | 146.6 | 42.9% | yes |
| SKU-110K test | 12 | 147.4 | 41.1% | yes |
| CC-BY-4.0 Polish pack | 12 | 60.0 | **9.7%** | **no** |

The third row is the reason precision, AP and count error are not reported for that set.
A model that finds a real product the annotator did not label is not wrong, and scoring
it as wrong would have manufactured the "over-counting" that R16 was careful to avoid.

![Detection accuracy](assets/22-yolo-vs-detr/accuracy.svg)

*Figure 1 — mAP50 (dark) and mAP50-95 (light) on the held-out SKU-110K test shard. Values
are read directly from `results.json`.*

### 5.2 Track A — identical data, identical protocol

Thresholds were chosen on validation by F1. All rows below are the disjoint test shard:
12 images, 1,769 annotated products, 4 CPU threads.

| Model | Family | Thr | mAP50 | mAP50-95 | Precision | Recall | F1 | Det/img |
|---|---|---|---|---|---|---|---|---|
| **yolo11s** | YOLO | 0.30 | **0.873** | **0.569** | **0.909** | 0.898 | **0.904** | 145.7 |
| yolo11n | YOLO | 0.30 | 0.851 | 0.542 | 0.889 | 0.873 | 0.881 | 144.8 |
| detr | DETR | 0.70 | 0.867 | 0.481 | 0.695 | **0.910** | 0.788 | 192.8 |
| dfine | DETR-family | 0.05 | 0.653 | 0.405 | 0.809 | 0.730 | 0.768 | 133.1 |
| yolos | DETR-family | 0.05 | 0.245 | 0.072 | 0.547 | 0.371 | 0.443 | 100.0 |

Reading this table honestly:

- **YOLO11s and DETR are close on mAP50** (0.873 vs 0.867) and on recall (0.898 vs
  0.910). DETR finds marginally more products.
- **YOLO11s is clearly better on everything that matters downstream**: precision 0.909 vs
  0.695, mAP50-95 0.569 vs 0.481, and F1 0.904 vs 0.788. DETR buys its recall by
  emitting 193 boxes per image against 147 real products, and 30% of those boxes are
  wrong.
- **D-FINE XL is not a contender as published.** At 62.5M parameters it scores 0.653
  mAP50. Its own card reports mAP50 0.4836 on its evaluation set and only 3,084 training
  steps, so this looks like an under-trained checkpoint rather than a weak architecture.
  It is not evidence against transformer detectors.
- **YOLOS-tiny is unusable** (0.245 mAP50, 0.371 recall). Its card declares no licence
  and no training detail.

![Precision and recall](assets/22-yolo-vs-detr/precision-recall.svg)

*Figure 2 — Precision (dark) and recall (light) at each model's validation-chosen
threshold. DETR's higher recall comes with visibly lower precision.*

### 5.3 Counting error — the metric that matters for ShelfSense

| Model | MAE (products/image) | WAPE | Bias (mean signed error) |
|---|---|---|---|
| **yolo11s** | **7.42** | **5.0%** | −1.75 |
| yolo11n | 9.33 | 6.3% | −2.67 |
| dfine | 35.00 | 23.7% | −14.33 |
| yolos | 47.42 | 32.2% | −47.42 |
| detr | 48.25 | 32.7% | **+45.42** |

Counting a 147-product shelf, YOLO11s is off by about 7 products in either direction.
DETR is off by about 48, almost all of it in one direction: it reports roughly 45 extra
products per image. D-FINE and YOLOS fail the opposite way, missing 14 and 47 products.
For a "how many facings are on this shelf" feature, the difference between a small
unbiased error and a large one-sided error is the whole feature.

![Count error](assets/22-yolo-vs-detr/count-error.svg)

*Figure 3 — Mean absolute count error per image (dark) and WAPE in percent (light).*

### 5.4 Duplicate detections and cap saturation

| Model | Predictions per matched product | Duplicate rate | Images at detection cap |
|---|---|---|---|
| yolo11s | 1.000 | 0.000 | 0/12 |
| yolo11n | 1.001 | 0.001 | 0/12 |
| dfine | 1.018 | 0.013 | 0/12 |
| yolos | 1.028 | 0.027 | 0/12 |
| detr | 1.115 | 0.100 | 0/12 |

No model hit its 300–400 box cap, so none of these counts is silently truncated. DETR
double-fires on 10% of matched products even in-domain; YOLO essentially never does.
This is a real difference between a set-prediction head and a grid-based detector with
NMS, and it is what a user sees as "the count is wrong".

### 5.5 Recall by product size

Share of image area per product: tiny <0.05%, small 0.05–0.2%, medium 0.2–1%, large >1%.

| Model | tiny (24) | small (617) | medium (1123) | large (5) |
|---|---|---|---|---|
| detr | **0.333** | **0.880** | **0.938** | 1.000 |
| yolo11s | 0.292 | 0.861 | 0.931 | 1.000 |
| yolo11n | 0.208 | 0.814 | 0.920 | 1.000 |
| dfine | 0.292 | 0.793 | 0.702 | 1.000 |
| yolos | 0.000 | 0.162 | 0.495 | 0.400 |

DETR is slightly better on the smallest products — the one slice where it leads. All
models struggle below 0.2% of image area, which is what a distant shelf or a phone photo
of a whole aisle produces. This is a resolution problem, not a family problem, and it
points at tiling for wide shots rather than at a different architecture.

### 5.6 Cross-store transfer — the correction to R16

Same checkpoints, a different retailer (CC-BY-4.0 Polish pack), thresholds carried over
unchanged from the SKU-110K validation choice. Only annotation-safe metrics are reported.

| Model | Recall of labelled | Boxes per labelled product | Predictions per matched product | Duplicate rate | Det/img | Self-overlap | Union coverage |
|---|---|---|---|---|---|---|---|
| yolo11s | **0.923** | 4.47 | **1.000** | **0.000** | 268 | **0.000** | 0.464 |
| yolo11n | 0.908 | 4.42 | 1.000 | 0.000 | 265 | — | — |
| detr | 0.836 | 5.89 | 1.194 | 0.158 | 353 | 0.362 | 0.490 |

Two facts settle R16's open question:

1. **YOLO11's own boxes never overlap each other** (self-overlap 0.000) and cover 46% of
   the image. Two different YOLO sizes independently agree on ~265 products per image.
   That is the signature of distinct products, not of repeated counting.
2. **DETR's boxes overlap each other on 36% of detections**, and 19% of matched products
   receive more than one box. Its higher raw count is partly genuine duplication.

So the 4.4× ratio is dominated by the 90% of the shelf that is unlabelled, and the real
over-counting is DETR's. R16's reading was right to refuse the "6.4× over-count" claim,
and can now be replaced with a measured one: on an unseen store, YOLO11 transfers
better (recall 0.923 vs 0.836) and duplicates nothing.

![Cross-store](assets/22-yolo-vs-detr/cross-store.svg)

*Figure 4 — Different retailer: recall of labelled products (dark) and duplicate rate
(light). Duplicate rate is annotation-independent and is the metric that separates
"missed nothing" from "counted twice".*

**What is still unknown:** the true number of visible products on those shelves. The set
is not exhaustively labelled, so no model's absolute count on it can be scored. The
self-overlap evidence says YOLO is not repeating itself; it does not prove 268 is exact.

### 5.7 SKU identity — every available checkpoint fails this gate

All five checkpoints are single-class product detectors, confirmed from their configs:
`{0: LABEL_0, 1: LABEL_1}` for DETR (0 is background), `{0: object}` for D-FINE and
YOLO11, `{0: LABEL_0}` for YOLOS. None can name a product. Detection gives *how many*;
identity needs a separate classifier or catalogue match.

The public data can support such a classifier, but its ceiling is set by label quality.
The CC-BY-4.0 pack's 100-row sample carries 6,000 boxes with **1,067 distinct labels**,
of which:

- 1,593 (26.6%) are `unknown_product` — the SKU was not in the source catalogue;
- 476 (7.9%) are `unreadable` — the category could not be determined;
- so **34.5% of labels are not identities at all**;
- labels mix granularity: `Winiary` (a brand) appears 73 times beside
  `Winiary Majonez Dekoracyjny 400 ml` (a full SKU) 55 times;
- 408 labels appear exactly once (long tail).

The honest conclusion: identity is achievable, but it needs the owner's product catalogue
and its own labelled crops. A classifier trained on these labels would inherit a third of
its training signal as "unknown" and inconsistent granularity.

### 5.8 Track C — deployment cost

| Model | Input | Params | Weights | p50 | p95 | Model RSS | Throughput |
|---|---|---|---|---|---|---|---|
| **yolo11n** | 640×640 | 2.6M | 10.6 MB | **107 ms** | 201 ms | **55 MB** | 9.3 img/s |
| **yolo11s** | 640×640 | 9.5M | 37.9 MB | 182 ms | 327 ms | 111 MB | 5.5 img/s |
| yolos | 512/1333 | 6.5M | 25.9 MB | 303 ms | 572 ms | 707 MB | 3.3 img/s |
| detr | 800/1333 | 41.6M | 166.3 MB | 1362 ms | 1883 ms | 717 MB | 0.7 img/s |
| dfine | 1024×1024 | 62.5M | 249.8 MB | 4329 ms | 15685 ms | 737 MB | 0.2 img/s |

![Latency](assets/22-yolo-vs-detr/latency.svg)

*Figure 5 — Per-image CPU latency, p50 (dark) and p95 (light), 4 threads, batch 1, at
least 36 timed repetitions per model.*

On one 4-core CPU with no GPU:

- YOLO11s is **7.5× faster** than DETR (182 ms vs 1362 ms) and uses **6.5× less memory**
  (111 MB vs 717 MB).
- YOLO11n at 107 ms is the only model here that comfortably supports a camera: 9.3
  frames per second on four CPU cores, which is enough for a walk-the-aisle video with
  frame sampling and track merging (R17).
- D-FINE XL's p95 of 15.7 s makes it unusable on CPU.

The resolution confound is real and disclosed: YOLO ran at 640×640, DETR at 800 short
side, D-FINE at 1024². Higher resolution should *help* accuracy, and DETR still loses on
precision, F1 and counting — so the direction of the result is not explained by
resolution. It is partly explained by model capacity (41.6M vs 9.5M parameters).

### 5.9 Failure analysis

Annotated overlays for every model are published as CI artifacts (`cross-store_*.jpg`,
`<model>_sku110k-test-*.jpg`). What the numbers and overlays show:

- **DETR's failure mode is over-firing.** It returns many high-scoring boxes on one
  product. Because its scores saturate near 1.0, raising the threshold does not cleanly
  separate duplicates from real detections — the best F1 on validation was at 0.7, and
  even there 30% of boxes were wrong.
- **YOLO11's failure mode is the small-product miss.** Its recall on tiny products is
  0.21–0.29, versus 0.92 on medium. The fix is resolution and tiling, not architecture.
- **Both models fail on products below 0.05% of image area.** A wide aisle photo will
  need either tiling or a closer camera.

### 5.10 Track B — matched fine-tuning: blocked, not skipped

The protocol's second comparison (which architecture learns better from the same data
with the same budget) requires GPU training of both families. This environment has no
GPU, no authorised Kaggle credentials and no dataset-transfer approval, so no run was
executed. Per the honesty rules, no training result is claimed.

What is ready when GPU access exists: the evaluation harness, the threshold-on-validation
protocol, the two data loaders, and the audit. What is missing is compute and the
owner's authorisation. Pre-registered budget: YOLO11s and DETR-R50, same 2,000 images
from the CC-BY-4.0 pack, same 640-pixel regime, 3 seeds, equal wall-clock, threshold
chosen on validation.

### 5.11 Simplest implementation path

| Option | Verdict |
|---|---|
| 1. Integrate a pretrained retail YOLO directly | **Yes, for detection and counting** — YOLO11s meets the accuracy and speed bar today. But no retail checkpoint is commercially licensed (all derive from SKU-110K), so this is a research/demo integration, not a shippable one. |
| 2. YOLO plus an existing product-recognition model | **Not yet** — no usable multi-class SKU checkpoint exists publicly (Section 5.7). Requires the owner's catalogue or a trained classifier. |
| 3. Fine-tune a pretrained YOLO | **The path to shipping** — fine-tune YOLO11 on the CC-BY-4.0 pack so the weights are commercially clean. GPU-blocked. |
| 4. Use DETR instead | **No evidence to justify it.** DETR wins only on tiny-product recall (0.333 vs 0.292) and loses on precision, counting, duplicates, speed, memory and size. Not grounds to change CORE. |

## 6. Limitations

- Twelve test images and eight validation images from one SKU-110K shard. Differences of
  a few mAP points are within sampling noise; the counting and latency gaps are far
  larger than that noise and are the findings relied on.
- One CPU machine. Latency varies between machines of the same core count (R14 recorded
  1.65×), so the ratios are the transferable quantity, not the milliseconds.
- SKU-110K is research-only. No result here licenses commercial deployment of any
  checkpoint tested.
- The cross-store set is partially labelled, so absolute count accuracy on it is
  unverified; only recall of labelled products, duplicates and self-consistency are
  reported.
- D-FINE XL and YOLOS-tiny appear under-trained by their own cards. Their results say
  nothing about transformer or YOLO architectures in general.
- No occlusion, glare, low-light or similar-packaging slices were measured.
- Track B did not run.

## 7. Decision

**Keep YOLO as the primary approach; do not change CORE, and do not adopt DETR.** This
is now backed by a comparison with matched training data, not by the R16 confound.

- **D19 — YOLO11 is the primary detector family.** Justified by F1 0.904 vs 0.788,
  counting MAE 7.4 vs 48.3, 7.5× lower latency and 6.5× lower memory at equal training
  data. YOLO11s for accuracy, YOLO11n for camera-rate processing.
- **D20 — Retail-trained checkpoints are research-only.** Every available retail
  checkpoint derives from SKU-110K (non-commercial), so none may ship. Shipping requires
  fine-tuning on the CC-BY-4.0 pack (D18), which is GPU-blocked.
- **D21 — Counting is measured, identity is not.** Detection is sufficient for visible
  counting today. SKU identity is a separate, unbuilt component and must not be promised
  in the dashboard until a classifier exists.

Acceptance criteria for calling the detector production-ready, pre-registered before any
store data is examined: counting WAPE ≤10% on fully labelled store images, recall of
labelled products ≥0.90, duplicate rate ≤0.02, p95 ≤500 ms per image on the target CPU.

## 8. Final questions

**1. Which pretrained retail YOLO models are available?**
Four families with downloadable weights were found: `chistopat/sku110k-yolo11` (YOLO11n
and s, ONNX + `.pt`, checksums published, the best documented), `jz67/localfirst-vision-yolo`
(YOLOv8n, AGPL), `hatuankiet/YOLOv12S_SKU110K` (`.pt`, MIT tag contradicted by its
Ultralytics lineage) and `sbfisher/yolov8l-sku110k` (no licence). Only the first is
verifiable and format-usable here.

**2. Can we download and directly integrate one?**
Yes, technically: 10.6 MB and 37.9 MB ONNX files, hashes verified, decoded with ONNX
Runtime and no Ultralytics dependency, 107–182 ms per image on CPU. Commercially, no:
the weights derive from SKU-110K.

**3. Is YOLO or DETR more suitable for ShelfSense?**
YOLO, on matched data. Equal-ish recall, better precision and counting, 7.5× faster,
6.5× smaller memory, 4.4× fewer parameters, and no duplicate detections. DETR leads only
on tiny-product recall.

**4. Can we avoid training entirely?**
For detection and counting, yes — for a research prototype. For anything shipped to a
retailer, no, because no commercially licensed retail checkpoint exists.

**5. If fine-tuning is necessary, what is the minimum practical requirement?**
A matched pilot: YOLO11s (or n) initialised from COCO weights, fine-tuned on ~2,000
images from the CC-BY-4.0 pack at 640 px, 3 seeds, threshold chosen on validation. One
GPU for a few hours per run. The exact budget is pre-registered in Section 5.10 and is
still to be measured — it is not claimed here.

**6. Can the selected model recognize individual retail SKUs?**
No. Every available checkpoint is single-class. Identity needs a classifier or catalogue
match, and the best public labels are 34.5% non-identities with inconsistent granularity.

**7. Which model offers the best balance of accuracy, speed, licensing and effort?**
YOLO11s for accuracy (F1 0.904, WAPE 5.0%, 182 ms, 111 MB). YOLO11n where camera-rate
matters (107 ms, 55 MB, F1 0.881). Neither is licence-clean for shipping; that is the
one blocker a better model cannot solve.

**8. What remains blocked, and what must the owner provide?**
Blocked: matched fine-tuning (GPU + authorisation), any commercial deployment
(commercially licensed weights), SKU identity (catalogue + labelled crops), planogram
scoring (slot ground truth), and true cross-store count accuracy (exhaustive labels).
Owner inputs: GPU access or approval of the Kaggle path; the product catalogue with SKU
names and images; permission for store imagery; and a decision on whether the dashboard
is internal-only (which would make AGPL YOLO usable) or distributed.

## 9. Sources

Accessed 2026-12-29. Weights were downloaded and hashed; none are redistributed here.

- [chistopat/sku110k-yolo11-object-detector](https://huggingface.co/chistopat/sku110k-yolo11-object-detector) — YOLO11n/s on SKU-110K; ONNX exports, `checksums.sha256`, `metrics.json`; card states "other", derived from SKU-110K, R&D artefacts only.
- [is36e/detr-resnet-50-sku110k](https://huggingface.co/is36e/detr-resnet-50-sku110k) — DETR-R50 on SKU-110K, Apache-2.0 tag, 400 queries.
- [benjamintli/dfine-xl_sku110k](https://huggingface.co/benjamintli/dfine-xl_sku110k) — D-FINE XL from `ustc-community/dfine-xlarge-obj365`, Apache-2.0 tag, card reports mAP50 0.4836 at 3,084 steps.
- [Bartek7630/yolos-tiny-sku110k-refined](https://huggingface.co/Bartek7630/yolos-tiny-sku110k-refined) — YOLOS-tiny on SKU-110K, no licence declared.
- [jz67/localfirst-vision-yolo](https://huggingface.co/jz67/localfirst-vision-yolo) — AGPL-3.0 YOLOv8n shelf checkpoints.
- [hatuankiet/YOLOv12S_SKU110K](https://huggingface.co/hatuankiet/YOLOv12S_SKU110K) — YOLOv12s on SKU-110K, MIT tag.
- [sbfisher/yolov8l-sku110k](https://huggingface.co/sbfisher/yolov8l-sku110k) — YOLOv8l on SKU-110K, no licence.
- [benjamintli/sku110k](https://huggingface.co/datasets/benjamintli/sku110k) — SKU-110K parquet redistribution; test and validation shards used here. Upstream dataset is research-only (CC-BY-NC).
- [shelfwise-by-form/SKUs_on_shelves_PL](https://huggingface.co/datasets/shelfwise-by-form/SKUs_on_shelves_PL) — CC-BY-4.0 Polish shelf imagery; ~27k images, ~2M annotations, ~8k SKUs; `unknown_product` and `unreadable` auxiliary classes.
- [SKU-110K dataset documentation](https://docs.ultralytics.com/datasets/detect/sku-110k) — single generic object class.
- [Ultralytics licensing](https://www.ultralytics.com/license) — AGPL-3.0 and enterprise options; relevant to any Ultralytics-derived weight.
- Prior ShelfSense studies: [R04](04-detector-selection.md), [R16](16-pretrained-retail-models.md), [R17](17-camera-video-capture.md), [R20](20-feasibility-results.md), [R21](21-final-recommendation.md).

## 10. Reproducibility

| Item | Value |
|---|---|
| Harness | `benchmarks/run_yolo_vs_detr.py` |
| Workflow | `.github/workflows/yolo-vs-detr.yml` |
| Results | `artifacts/yolo-vs-detr/results.json`, `cross-store.json`, `annotation-audit.json` |
| Data | SKU-110K `validation-00000-of-00002.parquet` (threshold selection), `test-00000-of-00007.parquet` (reporting), CC-BY-4.0 `sample-train.parquet` (cross-store) |
| Checkpoints | SHA-256 pinned in `shelfsense/infer/yolo_ultra_onnx.py`; HF revision resolved at run time |
| Runtime | ONNX Runtime 1.32 (YOLO, opset 17); torch 2.16 + transformers 5.27 (DETR, D-FINE, YOLOS) |
| Hardware | 4 vCPU, batch 1, 4 threads, ≥36 timed repetitions per model |
| Seeds | none — inference only, deterministic per run |

The numbers in Section 5 come from the local run recorded in `results.json`
(2026-12-29T14:21:37Z).

### 10.1 Independent remote reproduction

The same harness ran on GitHub Actions (`yolo-vs-detr`, run 52541307349, 4 vCPU
`ubuntu-latest`) and reproduced **every accuracy number and every chosen threshold
exactly**:

| Model | Threshold | mAP50 local | mAP50 remote | Recall local | Recall remote |
|---|---|---|---|---|---|
| yolo11n | 0.30 | 0.851 | 0.851 | 0.873 | 0.873 |
| yolo11s | 0.30 | 0.873 | 0.873 | 0.898 | 0.898 |
| detr | 0.70 | 0.867 | 0.867 | 0.910 | 0.910 |
| yolos | 0.05 | 0.245 | 0.245 | 0.371 | 0.371 |
| dfine | 0.05 | 0.653 | 0.653 | 0.730 | 0.730 |

The annotation audit also matched to the decimal (42.9%, 41.1%, 9.7% of area labelled).
Threshold selection therefore behaves deterministically across machines, which is what
makes the validation-then-test split meaningful.

Latency did not match, as expected: the remote runner is about 1.2× faster
(yolo11s 151.3 vs 182.0 ms; detr 960.8 vs 1362.2 ms). The conclusion is unaffected
because it rests on the ratio, which stays large on both machines — 6.4× remote,
7.5× local. Absolute milliseconds from either machine should not be quoted for a
customer's hardware.

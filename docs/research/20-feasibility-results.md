# R20 — Feasibility validation results

**Status:** complete (all measurements remote or reproducible; none in a store)
**Date:** 2026-12-29
**Work package:** R20
**Track:** A (public data) — the store half of feasibility stays in Track B
**Depends on:** R14 (benchmarks), R15 (prototype), R16 (models), R17 (video), R19 (runtimes)
**Related:** [decisions.md](decisions.md) D18, [blocked-work-packages.md](blocked-work-packages.md)

## 1. Question

Do the pieces actually work together — camera input, model, counting, backend — on
real shelf images and on video, with numbers rather than claims?

## 2. Prior work and repository context

R15 built the pipeline and proved the contracts on synthetic scenes. R14 measured
COCO detectors and found they detect nothing on shelves. This study asks the next
question: with a *retail-trained* model, what happens end to end, and what breaks?

## 3. Search method

Not a literature question. Four experiments were run, three of them in GitHub Actions
on a 4-vCPU runner so the numbers are reproducible by anyone with the repository:

| Run | Question | Experiment row |
|---|---|---|
| Pretrained detectors on real shelves, cross-store | does an existing model count? | X04-PRETRAINED-CROSS-STORE |
| Pretrained detector in-domain | is the checkpoint sound? | X06-PRETRAINED-SKU110K |
| Video sampling and merging | does a pan double-count? | X05-VIDEO-DEDUP |
| ONNX Runtime versus OpenVINO | is the serving choice right? | X07-RUNTIMES |

## 4. Evidence and quality

Measurements are `shelfsense-measured`. Data provenance is recorded in each result
file (URL, licence, sha256). The two real sets are E30 (CC-BY-4.0, partial
annotation) and E28 (non-commercial, full annotation). They are never pooled.

## 5. Results

### 5.1 Detectors on real shelves (cross-store, CC-BY-4.0)

12 images, 720 annotated products, 4 vCPU:

| Model | detections/img | count ratio | recall@0.3 | p50 |
|---|---|---|---|---|
| DETR-R50 SKU-110K (Apache-2.0) | 382.8 | 6.38 | 0.843 | 1027 ms |
| Grounding DINO tiny (Apache-2.0, zero-shot) | 3.7 | 0.06 | 0.000 | 7396 ms |
| YOLOX-S COCO (Apache-2.0) | 24.2 | 0.40 | 0.000 | 124 ms |
| empty floor (control) | 0 | 0.00 | 0.000 | 0 ms |

Two failures and one near-miss: the retail-trained model finds products but returns
about six boxes per product; the zero-shot model finds almost nothing; the COCO model
finds nothing.

### 5.2 Detector in-domain (SKU-110K held-out shard, non-commercial)

Remote CI run 52516022213, 12 images, 1,769 annotated products. A separate local
run reproduced every quality metric exactly:

| Model | mAP50 | mAP50-95 | precision | recall | count ratio | p50 (remote / local) |
|---|---|---|---|---|---|---|
| DETR-R50 SKU-110K | 0.880 | 0.485 | 0.581 | 0.920 | 1.58 | 817 / 1353 ms |
| Grounding DINO tiny (zero-shot) | 0.000 | 0.000 | 0.000 | 0.000 | 0.09 | 4774 / — ms |
| YOLOX-S COCO | 0.000 | 0.000 | 0.000 | 0.000 | 0.09 | 108 / 176 ms |
| empty floor | 0.000 | 0.000 | 0.000 | 0.000 | 0.00 | 0 / 0 ms |

The same weights that score 0.88 in-domain over-count 6.4× out of domain. That gap
is the single most important number in this study: it says the model is good and the
*transfer* is the problem.

### 5.3 Video: does a pan double-count?

Rendered 3200×720 shelf panned through a 1280×720 window, colour detector, so the
measurement isolates merging:

| Sampling step | Frames | Truth | Naive sum | Merged | Merged error |
|---|---|---|---|---|---|
| 80 px | 25 | 43 | 460 | 60 | +39.5% |
| 160 px | 13 | 43 | 235 | 39 | −9.3% |
| 320 px | 7 | 43 | 125 | 31 | −27.9% |
| 640 px | 4 | 43 | 70 | 24 | −44.2% |

Naive summation is never acceptable (1.6×–10.7× inflation). Merging is within 10% at
one sampling rate and degrades on both sides, so the rate is a real parameter, not a
constant.

### 5.4 Runtime

Same graph, 4 vCPU, 15 runs: ONNX Runtime 136.8 ms p50, OpenVINO 73.3 ms p50
(1.87×). Outputs agree to 0.001 mean absolute difference against a maximum output
magnitude of 3.745.

### 5.5 Compatibility, end to end

What was exercised: image decode (Pillow) → letterbox → ONNX/torch inference → decode
→ NMS → counting → slot states → overlay render → JSON observation. Video was
exercised as sampled frames through the same path. Two integration bugs were found
and fixed while doing this, both in the "plumbing" rather than the science:

1. the CC-BY-4.0 pack stores boxes as `[x1, y1, x2, y2]` normalised to 1000 on both
   axes, not `[x, y, w, h]`; the first version produced boxes outside the image and
   scored 0.000 mAP on data where the model actually scores 0.88. Caught only because
   a box had `y1 > y0` and the renderer refused to draw it;
2. transformers renamed `box_threshold` to `threshold` in the Grounding DINO
   post-processing call, which broke the adapter on the current release.

Both are the kind of defect that silently produces plausible-but-wrong numbers, which
is why the harness now refuses to report precision on partially annotated data.

### 5.6 Failure cases seen in the overlays

- **Over-firing on foreign shelves.** The DETR overlay is a grid of overlapping boxes
  covering products, price rails and empty sections. Nothing in the box set
  distinguishes a product from a shelf edge.
- **Zero-shot under-firing.** The Grounding DINO overlay marks one or two regions in
  an entire bay.
- **Reflective and dark packaging** loses detections; the right-hand column of the
  sample bay (dark blue cartons) is covered less densely than the bright cartons.
- **Empty shelves are not a class.** No evaluated model outputs "gap". Gaps must be
  derived from the planogram and the product boxes, as R06 specified, or learned as
  an extra class as E34 does.

### 5.7 What this does *not* establish

No number here is a ShelfSense accuracy claim on a retailer's shelves. There is no
store data, no planogram ground truth and no second annotator. The counts above are
about models and about the plumbing, on public data.

## 6. Limitations

- Small samples: 12 images per real set, one shard, one seed, one machine class.
- The licence-clean set cannot support precision, so the cross-store result is recall
  and a count ratio only.
- The video proof is a rendered pan with a colour detector; real footage adds blur,
  rolling shutter and compression.
- Latency varies about 2× between runs on shared runners.
- No SKU-level recognition was tested anywhere.

## 7. Decision

- **Feasibility is established for everything except store accuracy.** The pipeline,
  the model integration, the video merge, the runtime choice and the licence chain
  all work and are measured. Store accuracy remains blocked on store data (Track B).
- This confirms **D18** (fine-tune rather than ship a foreign model) and **D13**
  (merge tracks rather than sum frames).

## 8. Remaining questions

1. What does the same pipeline score on the owner's shelves? (needs Track B)
2. Does fine-tuning DETR-R50 on ~200 annotated images close the 6.4× over-count?
   (next experiment, needs data or the CC-BY-4.0 pack)
3. Which failure dominates after fine-tuning — missed products, duplicates, or gaps?

## 9. Sources

All measurements are this repository's own; the models and data are E27, E28, E30,
E31 and the runtime E50/E52. Artifacts: `artifacts/pretrained-retail/results.json`
(CI), `artifacts/video-poc/results.json`, `artifacts/runtime-comparison/results.json`.

## 10. Reproducibility

```bash
python3 benchmarks/run_pretrained_retail.py --real-set datto --limit 12 --models detr,grounding,yolox,empty
python3 benchmarks/run_pretrained_retail.py --real-set sku110k --limit 12 --models detr,empty
python3 benchmarks/run_video_poc.py --step 160
python3 benchmarks/run_runtime_comparison.py
```

CI: `.github/workflows/pretrained-retail.yml`. Results for the run quoted above are
from run 52513766037 (success, 2026-12-29).

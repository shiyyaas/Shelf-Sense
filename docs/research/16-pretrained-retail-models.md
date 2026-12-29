# R16 — Pretrained retail models

**Status:** complete (public sources plus remote benchmark; two real sets, one licence-clean)
**Date:** 2026-12-29
**Work package:** R16
**Track:** A (public data and public weights)
**Depends on:** R03 (datasets), R04 (detector selection), R13 (training), R14 (benchmarks)
**Related:** [decisions.md](decisions.md) D18, [risks.md](risks.md) K20, [20-feasibility-results.md](20-feasibility-results.md)

## 1. Question

Does a usable, already-trained retail shelf model exist — with downloadable weights,
a licence that permits use, and accuracy that holds outside its own training store —
or must ShelfSense fine-tune?

The question was deliberately asked before any training work, because the cheapest
implementation is the one that reuses an existing model. It splits into four:

1. Are there pretrained *retail* detectors with real weights, not just training code?
2. Do they survive a different retailer's shelves?
3. Can a zero-shot open-vocabulary model replace them?
4. If none of the above, what is the smallest fine-tuning step that works?

## 2. Prior work and repository context

- R03 concluded that public shelf datasets are non-commercial and carry no slot, gap
  or planogram labels. This study revises that conclusion: a CC-BY-4.0 dataset with
  SKU labels does exist (E29), which was missed in the first pass.
- R04 excluded Ultralytics and YOLOv12 on licence and set the Apache-2.0 default
  (D05), so every candidate here is judged against that.
- R14 measured CPU latency and found COCO weights detect nothing on shelves. This
  study replaces "nothing on shelves" with a measured alternative.
- R13 built the training path (Kaggle) but it is blocked on owner credentials (D08).

## 3. Search method

Hugging Face Hub was queried through its public API with `full=true` so that licence
and dataset metadata came from the model cards, not from guesses. GitHub was used for
code repositories, and arXiv for published accuracy. Roboflow Universe was checked
but its downloads need an API key, so no Roboflow weights were evaluated.

Queries: `shelf`, `retail shelf`, `shelf object detection`, `sku110k`, `sku-110k`,
`product detection`, `retail detection`, `empty shelf`, `planogram`, `out of stock`,
`grocery detection`, `grounding dino`, `owlv2`, `yolo-world`, `florence-2`.

66 unique models were returned across the shelf and SKU queries. Screening rule:
a model counted only if it (a) had weights in the repository, (b) named the data it
was trained on, and (c) had a declared licence. Most failed (c).

## 4. Evidence and quality

| ID | Candidate | Label | Licence | Weights verified |
|---|---|---|---|---|
| E27 | DETR-R50 fine-tuned on SKU-110K (`is36e`) | independently-reproduced | Apache-2.0 | yes, 167 MB safetensors |
| E56 | D-FINE XL fine-tuned on SKU-110K | repository-reported | Apache-2.0 | listed, needs D-FINE code |
| E31 | Grounding DINO tiny | independently-reproduced | Apache-2.0 | yes, 689 MB |
| E32 | OWLv2 | repository-reported | Apache-2.0 | not benchmarked |
| E33 | Florence-2 | repository-reported | MIT | not benchmarked |
| E36 | YOLO-World | repository-reported | AGPL-3.0 | excluded |
| E34 | `the-ones-ai/shelfsense` | repository-reported | AGPL-3.0 | excluded |
| E35 | `foduucom` shelf YOLOv8 | repository-reported | none declared | excluded |
| E57 | `yolo26s` produce detector | repository-reported | CC-BY-4.0 declared | not benchmarked |
| E28 | SKU-110K dataset | published | non-commercial | used for evaluation only |
| E30 | DattoResearch CC-BY-4.0 sample | repository-reported | CC-BY-4.0 | used for evaluation |

## 5. Results

### 5.1 Model matrix

| Model | Architecture | Weights | Classes | Training data | Published accuracy | Independent accuracy (here) | Size / formats | Licence | Integration effort | Maintenance | Main limitation |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DETR-R50 SKU-110K (E27) | DETR, ResNet-50, 400 queries | yes | 1 product class | SKU-110K | none stated on the card | mAP50 0.880 / mAP50-95 0.485, precision 0.581, recall 0.920 on a held-out SKU-110K shard | 167 MB safetensors, PyTorch; ONNX export possible | Apache-2.0 | low (transformers) | card updated 2024-12 | over-fires 6.4× on another retailer's shelves |
| D-FINE XL SKU-110K (E56) | D-FINE XL | yes | 1 product class | SKU-110K, from obj365 weights | none stated | not benchmarked | large, custom codebase | Apache-2.0 | medium | card updated 2026-01 | needs the D-FINE repository, not just transformers |
| Grounding DINO tiny (E31) | text-conditioned DETR | yes | open vocabulary | O365/GoldG/Cap4M/OpenImages/LAION | card benchmarks | 3.7 detections per 60-product shelf; recall 0.00 on real shelves, 0.03 on synthetic | 689 MB, PyTorch/ONNX | Apache-2.0 | low | active | dense repeated instances are out of distribution |
| OWLv2 (E32) | CLIP-style open vocabulary | yes | open vocabulary | not disclosed | card benchmarks | not benchmarked | medium, PyTorch/ONNX | Apache-2.0 | low | active | same family weakness expected |
| Florence-2 (E33) | seq2seq vision | yes | detection, OCR, caption | FLD-5B | card benchmarks | not benchmarked | medium-large | MIT | medium | active | not a dense-instance counter |
| `the-ones-ai/shelfsense` (E34) | YOLO11n/YOLO26n | yes | products, Empty-Space, Reduced | SKU-110K + Roboflow + pseudo-labels | precision/recall tags, no values | not benchmarked (licence) | 5.5 MB per checkpoint | AGPL-3.0 | low | active | AGPL; same name |
| `foduucom` shelf YOLOv8 (E35) | YOLOv8 | yes | products, empty shelves | undisclosed | 0.91 mAP@0.5 claimed | not benchmarked | 22.5 MB | none | low | stale (2023) | no licence, no data, no split |
| YOLO-World (E36) | open-vocab YOLO | yes | open vocabulary | per card | card benchmarks | not benchmarked | medium | AGPL-3.0 | low | active | AGPL |

Only one row has both a permissive licence and a retail-specific training set **and**
was independently measured: DETR-R50 on SKU-110K.

### 5.2 Measured: in-domain it works, cross-store it does not

Remote CI run 52516022213 (`pretrained-retail.yml`, `real_set=sku110k`), 4 vCPU,
12 images from the held-out SKU-110K test shard (non-commercial, evaluation only).
An independent local run on a different machine reproduced every quality metric
exactly, so these are not a single-run artefact:

| Metric | Remote CI | Local container |
|---|---|---|
| mAP50 | 0.880 | 0.880 |
| mAP50-95 | 0.485 | 0.485 |
| precision @0.3 | 0.581 | 0.581 |
| recall @0.3 | 0.920 | 0.920 |
| detections per image | 233.4 | 233.4 |
| annotated products per image | 147.4 | 147.4 |
| count ratio (predicted / annotated) | 1.58 | 1.58 |
| latency p50 | 0.82 s | 1.35 s |

Latency differs by 1.65× between two machines of the same core count, which is the
variability R14 already recorded. Quote the ratio, not the milliseconds.

The same weights on a different retailer's shelves (CC-BY-4.0 Polish store pack,
60 annotated products per image):

| Metric | Value |
|---|---|
| recall of annotated products @0.3 | 0.843 |
| detections per image | 382.8 |
| count ratio | **6.38** |
| latency p50 | 1.03 s per 768×1024 image |

Read together: the model *finds* products across stores (recall 0.84) but produces
about six boxes per annotated product on foreign shelves. It is not a counting
model out of the box. The visual audit says the same thing: the overlay places a
grid of overlapping boxes over the shelf, including on price rails and empty
sections.

A blank-image diagnostic separates "broken" from "out of domain": a white image
yields 386 detections but with a median score of 0.14, while a real shelf yields
400 detections with a median score of 0.99. The model is confident where it should
not be, which is domain shift, not a broken export.

### 5.3 Measured: zero-shot is not a shortcut

Grounding DINO tiny, prompted `product.`:

| Setting | Result |
|---|---|
| threshold 0.3, 12 SKU-110K shelves with 147 products each | 13.3 detections per image, recall 0.000 |
| threshold 0.3, single SKU-110K image with 121 products | 1 detection |
| threshold 0.15, same single image | 58 detections |
| threshold 0.15, 12 CC-BY-4.0 shelves | 3.7 detections per 60-product shelf, recall 0.00 |
| latency | 4.8 s per image remote, 7.4 s local (about 6× the retail detector) |

Zero-shot open-vocabulary detection does not survive dense, repetitive scenes, and
it is the slowest option measured. Prompt engineering moved the count from 1 to 58
on one image and did not rescue the general case.

### 5.4 Measured: generic COCO weights are a floor, not a candidate

YOLOX-S on the same shelves: 24.2 detections per image at 0.3, recall 0.00, and zero
detections on synthetic scenes. Consistent with R14. Kept as a control so that a
future fine-tune has a baseline to beat.

### 5.5 The licence-clean data finding

`shelfwise-by-form/SKUs_on_shelves_PL` (E29) is CC-BY-4.0, about 27k images, about
2M boxes and about 8k unique SKUs. That permits commercial fine-tuning with
attribution, which the earlier studies assumed was impossible. Two caveats kept it
from being used for training here: the download is 11.4 GB, and the per-image
annotation completeness is not stated — the 100-row sample annotates a fixed 60
products per image (6–11% of the image area), which is enough for recall but not for
precision.

## 6. Limitations

- The in-domain measurement uses 12 images from one shard. It is enough to establish
  that the checkpoint works and to bound it roughly, not to publish a number.
- The cross-store measurement cannot produce precision or AP, because the pack
  annotates only 60 products per image. Only recall and a count ratio are reported.
- SKU-110K is non-commercial, so this evaluation cannot be repeated on the shipped
  product's data; it is research evidence about a model, not a deployment licence.
- Roboflow Universe models were not evaluated: downloads need an API key.
- D-FINE XL, OWLv2, Florence-2 and the produce detector were screened but not run.
- Latency figures come from a shared 4-vCPU runner and vary between runs (R14
  recorded about 2× variability); quote the ratio, not the absolute.
- No SKU-level recognition was tested. Every model here answers "how many", never
  "which product".

## 7. Decision

- **D18 — fine-tune a retail-trained, permissively licensed detector; do not ship a
  foreign-trained model as-is, and do not rely on zero-shot.**

  The evidence: in-domain mAP50 0.88 shows the architecture and the training recipe
  are adequate; the 6.4× over-count on another retailer shows the weights are not
  transferable; zero-shot recall of 0.00–0.03 removes the no-training option; and
  COCO weights detect nothing. The smallest step that can work is fine-tuning
  DETR-R50-SKU110K (or D-FINE) on target-store shelves, which is cheap because the
  backbone is already retail-trained.

  Secondary decisions: keep Apache-2.0 as the licence gate (D05 unchanged); treat
  the CC-BY-4.0 Polish pack as the legal route to real training data if the owner
  has no store data; and keep YOLOX-COCO as the floor in every future benchmark.

## 8. Remaining questions

1. Does the owner have store imagery, or should fine-tuning start from the CC-BY-4.0
   Polish data? (owner)
2. Is a 1.0–1.4 s per-image CPU latency acceptable for the demonstration, or is a
   smaller input size required? (owner, Q06)
3. Should the second fine-tuning candidate be D-FINE XL (accuracy) or a smaller
   DETR (latency)? Decided by the first fine-tune's error analysis.
4. Does the retailer's licence allow derived weights from the CC-BY-4.0 pack to be
   shipped? Attribution is required; the answer is likely yes, but it needs a
   written check before release.

## 9. Sources

- E27 https://huggingface.co/is36e/detr-resnet-50-sku110k (Apache-2.0)
- E56 https://huggingface.co/benjamintli/dfine-xl_sku110k (Apache-2.0)
- E31 https://huggingface.co/IDEA-Research/grounding-dino-tiny (Apache-2.0)
- E32 https://huggingface.co/google/owlv2-base-patch16-ensemble (Apache-2.0)
- E33 https://huggingface.co/microsoft/Florence-2-base-ft (MIT)
- E34 https://huggingface.co/the-ones-ai/shelfsense (AGPL-3.0)
- E35 https://huggingface.co/foduucom/product-detection-in-shelf-yolov8 (no licence)
- E36 https://huggingface.co/Bingsu/yolo-world-mirror (AGPL-3.0)
- E57 https://huggingface.co/kenantabak/yolo26s-retail-produce-detection-22class-tr (CC-BY-4.0 declared)
- E28 SKU-110K, https://arxiv.org/abs/1904.00853 (non-commercial)
- E29 https://huggingface.co/datasets/shelfwise-by-form/SKUs_on_shelves_PL (CC-BY-4.0)
- E30 https://huggingface.co/datasets/DattoResearch/028-retail-shelf-logistics-dense-sample (CC-BY-4.0)

All accessed 2026-12-29.

## 10. Reproducibility

```bash
pip install -r requirements.txt -r requirements-research.txt
pip install torch --index-url https://download.pytorch.org/whl/cpu

# cross-store, licence-clean, partial annotation (recall only)
python3 benchmarks/run_pretrained_retail.py --real-set datto --limit 12 \
    --models detr,grounding,yolox,empty --out artifacts/pretrained-retail

# in-domain, non-commercial, fully annotated (AP)
python3 benchmarks/run_pretrained_retail.py --real-set sku110k --limit 12 \
    --models detr,empty --out artifacts/pretrained-retail-sku110k
```

Remote runs: `.github/workflows/pretrained-retail.yml` (push or `workflow_dispatch`
with `real_set=sku110k`). Data is fetched at run time and hashed, not committed.
Experiment rows: X04-PRETRAINED-CROSS-STORE, X06-PRETRAINED-SKU110K, X08-DETR-SATURATION.

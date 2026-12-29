# R03 — Datasets and annotation

**Status:** partial (public datasets verified; store data blocked)
**Date:** 2026-12-29
**Work package:** R03
**Track:** A for public data, B for store data
**Depends on:** R00, R01
**Related:** [01-existing-solutions.md](01-existing-solutions.md), [06-shelf-arrangement.md](06-shelf-arrangement.md), decisions D04 and D06, risks K02 and K05

## 1. Question

Which public and store-specific datasets can support the four things the approved system must do — localization, SKU identity, visible counts and shelf-layout ground truth — and what do the data rights allow?

## 2. Prior work and repository context

CORE.md requires detection of predefined products, counting, empty-space detection and misplaced-product detection against a predefined arrangement. [PLAN.md](PLAN.md) §5.1 proposed 10–20 SKUs, 2–3 bays and 300–500 images. R01 established that no public implementation reports misplacement detection, which makes layout ground truth the scarce label rather than the plentiful one.

## 3. Search method

GitHub repository search for the named datasets, then the official project page or README for each. Query rows are in [search-log.csv](search-log.csv) under study `R03`. Three candidate datasets were read; two are usable for a labelled prototype and none is usable for a commercial model.

## 4. Evidence and quality

| ID | Dataset | Images | Classes | Licence verified | Label |
|---|---|---|---|---|---|
| E06 | SKU-110K (Goldman et al., CVPR 2019) | 11,743 per the Ultralytics redistribution (paper states 11,762) | 1 (`object`) | academic, non-commercial only | published |
| E07 | RPC (Retail Product Checkout) | 53,739 exemplar + 6,000 val + 24,000 test checkout | fine-grained product categories; count not stated in the section read | CC BY-NC-SA 4.0 | published |
| E08 | Products-10K (JD AI) | catalogue images, 10,000 products | product categories | licence not stated on the project page | published |

## 5. Results

### 5.1 What the approved system needs versus what public data supplies

The system needs four label types. They are not equally available.

| Requirement | What the label looks like | SKU-110K | RPC | Products-10K | Store capture |
|---|---|---|---|---|---|
| Localization of products | box per facing | ✔ ~1.7M boxes, dense scenes | ✔ checkout boxes | ✘ (one product per image) | required for retailer SKUs |
| Named SKU identity | class per product | ✘ single generic class | ✔ isolated exemplars per category | ✔ catalogue per product | required |
| Visible count | one unit per visible facing | ~ derivable from boxes, no count label | ✘ baskets, not shelves | ✘ | required |
| Shelf layout / slot truth | slot polygons with expected SKU and capacity | ✘ | ✘ | ✘ | **only source** |
| Misplacement | slot with a product that should not be there | ✘ | ✘ | ✘ | **only source** |

Two conclusions follow.

1. **No public dataset contains slot or planogram labels.** The two capabilities that distinguish ShelfSense from a product detector — empty-slot truth and misplacement — have no public ground truth at all. R06 cannot be evaluated on public data; it can only be prototyped and hand-audited.
2. **No public dataset holds named SKU labels in shelf scenes.** SKU-110K has shelf scenes without identity; RPC and Products-10K have identity without shelves. Training a SKU-aware shelf detector on public data alone is a two-stage guess: detect facings, then classify crops with a model trained on isolated product photos. That gap is exactly the domain shift R04 must measure rather than assume away.

### 5.2 Rights

- **SKU-110K:** the dataset README states it is "provided for the exclusive use by the recipient and solely for academic and non-commercial purposes". It is usable for a labelled research prototype and for the R04 licensing comparison, and it must not be part of a model trained for or shipped to a retailer. Recorded as D04.
- **RPC:** CC BY-NC-SA 4.0. Non-commercial and share-alike. Also the wrong domain: checkout baskets, not shelves. Useful only for generating hard negatives and for testing whether a classifier trained on isolated products survives on shelf crops.
- **Products-10K:** the project page does not state the licence in the section read, and the dataset is catalogue photography. Recorded as `unclear`; not downloadable-usable until terms are read at the download page.

### 5.3 Version drift is real and must be pinned

The paper reports 11,762 SKU-110K images; the Ultralytics redistribution used by the reference repositories reports 11,743 with an 8,219/588/2,936 split, and one candidate repository reports 8,185/584/2,920 "via the Ultralytics layout". Three different counts for one dataset means the splits are not interchangeable. Any SKU-110K number in a ShelfSense report must name the exact copy, its download date and a checksum, or it cannot be compared with anyone else's.

### 5.4 Annotation cost is the binding constraint for store data

Given §5.1, store capture is mandatory, and the expensive part is not photography but labelling four interlinked things per image: boxes, SKU class, slot state, and the planogram those slots belong to. PLAN §5.1 already says to measure annotations per hour on a small pilot before committing to 300–500 images. This study adds the reason it matters: a planogram must be drawn once per bay and versioned, so a bay whose layout changes mid-study invalidates slot labels for that bay rather than just adding more of them.

## 6. Limitations

- Products-10K terms were not verified beyond the project page, so it is recorded as unclear and excluded from planning.
- The RPC category count was not extracted; the checkout domain makes it a secondary source regardless.
- No commercial shelf dataset was surveyed. Retail-specific commercial datasets exist and cost money; they were out of reach for this pass and must be covered in R10 costing if the owner prefers buying data to capturing it.
- Store capture is entirely unmeasured: no annotation rate, no bay, no SKU list. Everything in §5.4 is reasoning from the label taxonomy, not from a pilot.

## 7. Decision

- **D04 — SKU-110K is a research-only dataset for ShelfSense.** Prototypes trained on it are labelled non-commercial in every report and are never the basis of a retailer-facing claim.
- Store capture is a **hard prerequisite** for R06 and for any SKU-identity claim. It cannot be substituted with public data, and no substitute is claimed.
- Every dataset reference in ShelfSense records: exact source, version, download date, checksum, licence and split sizes, in the manifest format defined in [schemas/README.md](schemas/README.md).

## 8. Remaining questions

1. Which commercial shelf datasets are affordable, and at what price and terms? Owner: repository owner, for R10 costing.
2. What is the real annotation rate for a four-label-type image, measured on ten pilot images? Owner: repository owner, before G2.
3. Does the owner prefer buying a labelled shelf dataset over capturing in-store, given that neither supplies the retailer's own planogram? Owner: repository owner, before G2.

## 9. Sources

Accessed 2026-12-29; nothing redistributed.

- Goldman, E., Herzig, R., Eisenschtat, A., Goldberger, J., Hassner, T. (2019). *Precise Detection in Densely Packed Scenes*. CVPR 2019. <https://arxiv.org/abs/1904.00853>. Dataset repository and terms: <https://github.com/eg4000/SKU110K_CVPR19> ("academic and non-commercial purposes").
- Ultralytics. *SKU-110K dataset*. <https://docs.ultralytics.com/datasets/detect/sku-110k/>. 11,743 images, 8,219/588/2,936, single class `object`, 17.2 GB.
- Wei, X.-S., Cui, Q., Yang, L., Wang, P., Liu, L., Yang, J. *RPC: A Large-Scale Retail Product Checkout Dataset*. <https://rpc-dataset.github.io/>. Licence: CC BY-NC-SA 4.0.
- *Products-10K*. JD AI Research. <https://products-10k.github.io/>. Licence not stated on the page.
- AbhayJuloori. *Shelf Gap Detection*. Split figures quoted from its README, commit `bb7b55bc93f1`. <https://github.com/AbhayJuloori/shelf-gap-detection-yolov8-sku110k>

## 10. Reproducibility

- Extraction rows `E06`–`E08` in [evidence.csv](evidence.csv); search rows in [search-log.csv](search-log.csv) under `R03`.
- Manifest template: [schemas/README.md](schemas/README.md). No manifest is committed yet because no dataset has been downloaded; downloading SKU-110K (17.2 GB) is deliberately deferred until a GPU runner exists (D03), so that a download is not wasted.
- No experiment rows: no training or evaluation was run in this study.

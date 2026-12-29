# R01 — Existing solutions

**Status:** complete (public-data scan; no candidate was executed)
**Date:** 2026-12-29
**Work package:** R01
**Track:** A
**Depends on:** R00
**Related:** [PLAN.md](PLAN.md) §2, [03-datasets.md](03-datasets.md), [04-detector-selection.md](04-detector-selection.md), decisions D05 and D07

## 1. Question

What already solves the approved ShelfSense problem — in open source, in research and commercially — what works, what fails, and what can legally be reused?

Sub-questions:

1. Does any public repository cover the full proposed workflow (upload, detect, count, empty slots, misplaced products, dashboard, history, notifications)?
2. Which of them are reproducible enough to be evidence rather than an advertisement?
3. What can ShelfSense legally reuse: code, weights, datasets, or only ideas?

## 2. Prior work and repository context

CORE.md defines the approved system: YOLO detection of predefined products in uploaded shelf images and videos, visible counts, empty shelf spaces, misplaced products against a predefined arrangement, a web dashboard with product management and history, inventory insights and low-stock notifications. [PLAN.md](PLAN.md) revision 1 had already named three repositories from a small GitHub scan and had not recorded their licence status. This study completes that scan and settles the reuse question.

## 3. Search method

Sources: GitHub REST API repository search (sorted by stars, first page of six results per query), plus direct inspection of each candidate's README, root tree, latest commit and licence metadata through the same API. Dates: 2026-12-29. No code was cloned and no demo was executed; every claim below is either read from a file in the repository or marked as unverified.

| Query | Results returned | Screened | Retail-relevant | Excluded |
|---|---|---|---|---|
| `retail shelf detection` | 195 | 6 | 6 | 0 |
| `planogram compliance` | 553 | 6 | 1 | 5 (unrelated automation, chatbot and skill-registry projects) |
| `shelf gap detection` | 24 | 6 | 6 | 5 (duplicate forks, no licence) |
| `on-shelf availability` | 19 | 6 | 6 | 4 |

Nineteen unique retail-relevant repositories were screened in the first round and five repositories plus one dataset were read in detail. The `planogram compliance` query is dominated by unrelated projects, so it needs a narrower follow-up (recorded in [search-log.csv](search-log.csv)).

## 4. Evidence and quality

Every source below has an extraction row in [evidence.csv](evidence.csv). Scores are 0 missing, 1 partial, 2 clear, for problem match, accessible implementation, data/split transparency, quantitative evaluation, reproducibility and licence clarity.

| ID | Source | Scores | Label |
|---|---|---|---|
| E01 | Retail-Shelf-Object-Detection-with-YOLOv8 | 2/1/0/0/0/0 | repository-reported |
| E02 | Smart-Retail-Inventory-Monitoring | 2/1/0/0/0/0 | repository-reported |
| E03 | shelf-gap-detection-yolov8-sku110k | 2/2/2/2/1/1 | repository-reported |
| E04 | on-shelf-availability (Databricks) | 1/0/0/0/0/1 | repository-reported |
| E05 | retail-shelf-monitor | 2/1/1/1/0/0 | repository-reported |
| E06 | SKU-110K dataset | 2/2/2/2/1/2 | published |

## 5. Results

### 5.1 Licence position across the field

Of the 19 unique retail-shelf repositories returned by the first page of four GitHub searches, **none carried a permissive or copyleft open-source licence**. One carried a proprietary platform licence (Databricks), and the rest had no licence file at all. Among the three repositories named in the plan, two have no licence and the third is MIT code trained on a non-commercial dataset.

Consequence: the open-source retail shelf-monitoring field is a source of **ideas and failure modes**, not of reusable code. Reuse requires written permission from an author who currently grants none.

### 5.2 Comparison matrix

`✔` present, `~` partial or unclear, `✘` absent. Licence column is the reuse verdict, not the repository's claim.

| Capability (from CORE.md) | E01 | E02 | E03 | E04 | E05 |
|---|---|---|---|---|---|
| Upload still image | ✔ | ✔ | ✔ | ✘ | ✔ |
| Upload video / camera | ✔ (webcam) | ✔ (stream, file) | ✘ | ✘ | ✘ |
| Detect predefined products | ✔ | ✔ (4 SKUs) | ✔ (generic product) | ~ | ✔ (generic product) |
| Named SKU identity | ~ | ✔ (fixed list of 4) | ✘ | ~ | ✘ |
| Visible count with numbers | ✔ | ✔ | ~ (facings) | ~ | ~ |
| Empty-space detection | ✘ | ~ (blocked view) | ✔ (interior gaps) | ~ | ✔ (derived gaps) |
| Misplaced product vs planogram | ✘ | ✘ | ✘ | ✘ | ✘ |
| Dashboard | ✔ (Gradio) | ✔ (React) | ✔ (FastAPI + docs page) | ✔ (Databricks) | ~ |
| History / persistence | ✘ | ✔ (SQLite/Supabase) | ✘ | ~ | ✘ |
| Low-stock notification | ✘ | ✔ (dashboard events) | ~ (restock flag) | ~ | ~ |
| Evaluation on a test split | ✘ | ✘ | ✔ | ✘ | ~ |
| Reproducible weights | ✘ (removed) | ✘ (expected locally) | ✔ (documented run) | ✘ | ✘ |
| Reusable licence | ✘ | ✘ | ~ (code MIT, data non-commercial) | ✘ | ✘ |

No candidate covers misplacement against a predefined arrangement, and none pairs measured accuracy with a reusable licence. The gap between "detect products" and "tell a store what is missing and where it should be" is where all five implementations stop.

### 5.3 What each candidate actually contributes

- **Retail-Shelf-Object-Detection-with-YOLOv8 (E01).** YOLOv8 fine-tune served through Gradio with image and webcam input and per-class counts. Its last commit, `Remove model from GitHub tracking`, leaves the repository without the model that produced its screenshots, so nothing about it can be reproduced. Contribution: an interface shape (upload plus count table). Not reusable.
- **Smart-Retail-Inventory-Monitoring (E02).** The most requirement-relevant of the five. It separates `shelf_stock`/`visible_stock` from `actual_stock`, freezes the visible count when a segmentation-plus-background-subtraction check says the view is blocked, and refuses to let the camera modify real inventory. That is exactly the measurement boundary in PLAN §1 and AGENTS.md. It is also instructive as a failure case: four hard-coded SKUs, a model file that is not committed, and the entire repository pushed within one day, which is a demo rather than an operating system. Contribution: two requirements adopted below.
- **shelf-gap-detection-yolov8-sku110k (E03).** The only candidate with a real evaluation. YOLOv8s fine-tuned at 640 px on SKU-110K, reported test mAP@0.50:0.95 = 0.608, mAP@0.50 = 0.939, precision 0.910, recall 0.886, single seed on 2×T4. It also reports the two numbers that matter more than mAP: gap flags reach F1 0.597 against a reference generated by running the same rules on the annotated boxes, and a hand audit of 25 photos finds only 41 of 152 flagged gaps are genuinely empty (27% precision). Its own limitation list names the failure modes: glass cooler doors, steeply angled stacked boxes, thin overlapping facing packs, signage in front of shelves, and empty space at the photo edges. Contribution: the strongest public calibration for R06, and independent confirmation that box-derived gap labels are not ground truth.
- **Databricks on-shelf-availability (E04).** A commercial-shaped accelerator: notebooks orchestrated as a multi-step job inside a paid Databricks tenancy, under a licence that permits use only with Databricks Platform Services. It has no public evaluation and cannot be run or read as evidence outside that platform. Contribution: proof that commercial on-shelf-availability analytics exists as a product category, and a reminder that the realistic competitor is a paid platform, not a GitHub repository.
- **retail-shelf-monitor (E05).** YOLO11n on SKU-110K with row clustering and an on-shelf-availability score (occupied width over total width) trained on a laptop RTX 3060. It records an operational finding worth carrying into R04: the default `max_det=300` caps detections below the roughly 700 boxes a dense shelf can contain, and the cap is silently applied unless raised. Contribution: the `max_det` trap, now written into PLAN §6.1.

### 5.4 Feature coverage against the approved system

Reading the matrix by row rather than by repository:

- Product detection is solved at the "there are objects here" level by four of five candidates.
- Named SKU identity is attempted only by the four-class demo, and nothing in the field addresses near-identical packaging.
- Visible counting appears in three candidates but none reports count error against a hand count.
- Empty space is attempted by three candidates, and the one that measured it found 27% precision.
- Misplaced-product detection against a predefined arrangement appears in **zero** candidates.
- Durable history and low-stock notification appear in one demo, unmeasured.

## 6. Limitations

- Screening covered the first page of six results per query. Repositories outside that window, and repositories whose description does not use the query words, were not seen.
- No code was cloned, built or run. Reported metrics are the authors' own, at a single commit, and are labelled repository-reported. The 27% hand-audit figure is one reviewer on 25 photos, not a benchmark.
- Star counts and commit dates reflect 2026-12-29 and will drift. Commit SHAs are recorded so the inspection can be repeated.
- The `planogram compliance` query returned mostly noise, so commercial planogram products (which exist) are under-represented in this scan. They are covered only indirectly through the Databricks accelerator.
- Absence of a licence file was read as "no permission granted", which is the conservative reading. It is not a legal opinion.

## 7. Decision

Adopted, recorded in [decisions.md](decisions.md):

- **D07 — do not reuse code from the three scanned repositories.** Two have no licence; the third is MIT code on non-commercial data. Ideas, interface patterns and failure modes may be adopted; code and weights may not.
- **D05 — default detector family is Apache-2.0**, because the field's default (Ultralytics YOLO, AGPL-3.0) is incompatible with a closed dashboard.
- **Adopted requirement (feeds R05 and R09):** every number shown to a user must carry its source — visible-on-shelf measurement, unknown actual stock, or billing-owned stock — and a blocked or unreadable view freezes the last verified observation instead of writing a zero. This is taken from E02's design, not its code.

Rejected:

- Copying E03's row-and-gap pipeline as a starting point. Its own hand audit shows 27% precision, and its reference labels are detector-derived, which PLAN §6.3 forbids as truth. Its *evaluation discipline* (validation-selected operating point, single test application, published seal failure modes) is worth copying; its method is not.

Remaining gap this study could not close: no public implementation reports **misplaced-product detection against a planogram**. That makes R06 the highest-risk work package, not R04.

## 8. Remaining questions

1. Are there commercial planogram-compliance products with published accuracy that ShelfSense should benchmark against narratively? Owner: repository owner, before G3.
2. Does any of the five candidate authors grant written permission for reuse on request? Owner: repository owner, only if a specific component proves valuable.
3. Should the `planogram compliance` search be repeated with code-search syntax rather than repository search? Owner: R06 owner, next search round.

## 9. Sources

Accessed 2026-12-29. Licences verified from repository metadata or published pages; nothing redistributed.

- riashah1204. *Retail Shelf Object Detector Using YOLOv8*. GitHub, commit `b7db94426c64` (2026-03-30). No licence file. <https://github.com/riashah1204/Retail-Shelf-Object-Detection-with-YOLOv8>
- mzeshanqaisar. *Real-Time Mart Camera Inventory System*. GitHub, commit `5ab71b66cbc0` (2026-07-22). No licence file. <https://github.com/mzeshanqaisar/Smart-Retail-Inventory-Monitoring-Using-Computer-Vision>
- AbhayJuloori. *Shelf Gap Detection for Restock Flags (YOLOv8 on SKU-110K)*. GitHub, commit `bb7b55bc93f1` (2026-11-05). Code MIT; data non-commercial. <https://github.com/AbhayJuloori/shelf-gap-detection-yolov8-sku110k>
- Databricks Industry Solutions. *on-shelf-availability*. GitHub, licence: use only in connection with Databricks Platform Services. <https://github.com/databricks-industry-solutions/on-shelf-availability>
- rickhaile. *retail-shelf-monitor*. GitHub. No licence file. <https://github.com/rickhaile/retail-shelf-monitor>
- Goldman, E., Herzig, R., Eisenschtat, A., Goldberger, J., Hassner, T. (2019). *Precise Detection in Densely Packed Scenes*. CVPR. <https://arxiv.org/abs/1904.00853>. Dataset: academic and non-commercial use only.
- GitHub REST API, repository search and repository metadata, 2026-12-29. <https://docs.github.com/en/rest>

## 10. Reproducibility

- Search rows: [search-log.csv](search-log.csv), study column `R01`.
- Extraction rows: [evidence.csv](evidence.csv), `E01`–`E06`.
- Repeat a claim with `curl -sS -H "Accept: application/vnd.github+json" https://api.github.com/repos/<owner>/<repo>` and `.../readme`, then compare against the commit SHA above.
- No experiment rows: nothing was built or run, by design. R01 is a reading study.

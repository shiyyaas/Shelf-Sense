# ShelfSense — Research Plan

**Status:** Research protocol, revision 2. Studies are executed and linked from the [research index](README.md); this file remains the protocol, not a research result.  
**Scope:** [CORE.md](../../CORE.md) · **Working rules:** [AGENTS.md](../../AGENTS.md)  
**Prepared:** 2026-12-29 · **Revised:** 2026-12-29 (revision 2)

**Revision 2 changes** (defects found in revision 1 and their fixes):

1. Every path downstream of R02 was blocked until a store exists, so the protocol could not begin. Added execution tracks in §1.1 and a public-data fallback gate.
2. No work package covered the research toolchain or the CI that G5 depends on, although [AGENTS.md](../../AGENTS.md) requires remote builds. Added R00.
3. Sprint 2 started R08, which depends on R04 then scheduled in sprint 3. Re-sequenced in §11.
4. Licensing was treated generically. Verified evidence shows the hard constraints: SKU-110K and RPC are non-commercial, and the dominant YOLO implementation is AGPL-3.0. Added §9.1 hard gates and an explicitly licensed detector fallback in §6.1.
5. Gap and misplacement targets were single numbers with no staging, although a published row-gap method reaches only 27% hand-audited precision. The target is now staged in §7.
6. Acceptance targets had no sample-size justification, no pre-registered exclusion rule and no decision rule when a target is missed. Added §7.1.
7. Open decisions had no owner or deadline. Added the decisions register requirement (§11).
8. Counting unit, inter-annotator agreement statistic, video metrics and degenerate baselines were undefined. Defined in §5.1, §6.1 and §6.2.
9. The GPU-training requirement conflicted with the no-local-build rule without naming the constraint. Stated precisely in §9.
10. The source table in §2 and §12 was refreshed with verified licences and commit SHAs; see [01-existing-solutions.md](01-existing-solutions.md).

## 1. Purpose and boundaries

Determine the most reliable, feasible and reproducible implementation of the approved ShelfSense system for an actual retail environment. Research is meant to reduce engineering and deployment risk, not expand the feature set. A functioning existing solution is useful evidence, not a reason to invent new features.

In scope: predefined product detection in shelf images and uploaded videos, visible product counts, empty shelf areas, misplaced products relative to a predefined arrangement, product management, web dashboard, durable analysis history, inventory insights, low-stock notifications and visual analytics.

Out of scope for this research: live continuous camera monitoring, multi-store management, predictive inventory, POS integration, autonomous purchasing and tracking customers. The first three remain future scope as stated in CORE.md. No target store, SKU list, camera, compute budget, stack or production acceptance thresholds have yet been selected. Record those as open decisions.

**Important measurement boundary:** a camera observes visible product instances/facings, not quantities hidden behind them, backroom stock or sales. Display and evaluate shelf-visible counts as such. Unknown, obstructed or failed observations must not silently become zero stock.

### 1.1 Execution tracks

The plan mixes work that needs no store with work that cannot start without one. Keeping them separate stops the whole protocol from waiting on the slowest input.

| Track | Work packages | Blocking inputs |
|---|---|---|
| A — literature and public data | R00, R01, R03, R04, R05 and R06 protocol design, R08 preliminary framing, R12 partial | None beyond repository and internet access. |
| B — field study | R02 and every measurement of retailer-SKU accuracy: measured R04–R07, R09 workflow tests, R10 target-hardware benchmark, R11 pilot | Store permission, SKU list, capture device, annotation capacity, GPU or bought training time, target hardware. |

Rules for the split:

- Track A may run to completion alone. A model trained only on public data is a prototype and is reported as such; it cannot support a claim about the retailer's SKUs or shelves.
- Track B cannot be replaced by Track A evidence. If Track B stays blocked, the deliverable is a documented public-data prototype plus the blocked-input record, not a weakened set of real-store conclusions.
- Results from both tracks are never merged into one accuracy figure.

## 2. Preliminary methodology research

The protocol adapts the software engineering literature-review process of Kitchenham and Charters [1] and transparent search/screening reporting from PRISMA [2]. It combines a targeted evidence review with engineering benchmarks and a supervised real-store pilot. It is a rapid, reproducible review, not a claim to have completed a formal systematic review or meta-analysis.

A GitHub-first scan identified three relevant repositories. Licences, commit SHAs and claim checks are recorded in [01-existing-solutions.md](01-existing-solutions.md):

| Candidate | Verified state (2026-12-29) | Follow-up |
|---|---|---|
| [Retail-Shelf-Object-Detection-with-YOLOv8][3] | YOLOv8 + Gradio, image and webcam input, per-class counts. **No licence**; weights removed from tracking in the last commit, so the model is not reproducible from the repository. | Excluded from reuse; counts as an interface reference only. |
| [Smart-Retail-Inventory-Monitoring][4] | React + FastAPI + OpenCV, separates `visible_stock` from billing-owned `actual_stock`, freezes counts behind a blocked-view check. **No licence**; four fixed SKUs; single-day commit history; ships a test video and a Supabase schema. | Excluded from reuse; the visible-vs-actual stock split is adopted as a requirement (R05, R09). |
| [shelf-gap-detection-yolov8-sku110k][5] | **MIT code**, SKU-110K data (non-commercial). YOLOv8s at 640 px, test mAP@0.50:0.95 = 0.608 (author-reported, single seed, 2×T4). Gap flags reach F1 0.597 against a box-derived reference, and only 27% precision in a 25-photo hand audit. | Best available reference for R06. The box-derived reference is exactly the pseudo-label the protocol forbids as independent truth, so the hand audit is the more informative number. |

These remain repository self-reports; runtimes and results have not been independently reproduced. A scan of 195 GitHub repositories for retail shelf detection found that almost none carry a licence, so reuse is the exception rather than the default.

The SKU-110K paper establishes dense shelf detection as a benchmark [6], but the distributed YOLO dataset supplies one generic object class rather than named SKU classes [7], and its own README restricts it to academic, non-commercial use. It cannot validate SKU identity, planogram compliance or commercial deployment. Model metrics and hardware comparisons should follow version-pinned evaluator procedures [8,9]. Licensing is a deployment gate, not an afterthought: the Ultralytics toolchain that all three candidates use is AGPL-3.0 [10].

## 3. Research questions and work packages

Each package must produce the linked study from [studies/_TEMPLATE.md](studies/_TEMPLATE.md), the evidence rows in `evidence.csv`, a decision in `decisions.md` and its unresolved questions. Use the dependencies to sequence research. Do not build a full feature just to research it; implement only minimal disposable or reusable experiments needed to test an uncertain assumption.

| ID | Question and investigation | Deliverable | Depends on | Track |
|---|---|---|---|---|
| R00 | Can research runs be reproduced and validated remotely? Pin the environment, define the dataset/planogram manifest schemas, log searches, and add a CI job that checks the research artifacts. | [Toolchain and CI](00-toolchain.md), `schemas/`, `.github/workflows/research-checks.yml` | — | A |
| R01 | What existing GitHub, academic and commercial systems already solve the approved problem? What works, what fails, what can be legally reused? | [Existing solutions](01-existing-solutions.md) and comparison matrix | R00 | A |
| R02 | What does the intended retailer actually need from a shelf inspection? Measure current manual workflow, camera distances, expected arrangement, product turnover and acceptable error/response time. | [Field requirements](02-field-requirements.md) and capture protocol | R01 | B |
| R03 | Which public and store-specific datasets support localization, SKU identity, counts and layout ground truth? Compare data rights, domain coverage and annotation costs. | [Datasets and annotation](03-datasets.md), data dictionary and split manifest | R00, R01 | A (public data), B (store data) |
| R04 | Which detector family/scales and inference configurations provide the best detection/identification trade-off within licensing and compute constraints? | [Detector selection](04-detector-selection.md), baseline and benchmark | R03 | A (public), B (retailer SKUs) |
| R05 | How can visible per-SKU counts and video snapshot summaries be estimated without double counting or claiming hidden stock? | [Counting](05-counting.md), error analysis and aggregation contract | R03, R04 | A protocol, B measurement |
| R06 | How can the system reliably determine gaps and misplaced products relative to expected shelf geometry, including obstruction and partial framing? | [Shelf arrangement](06-shelf-arrangement.md), annotated slot benchmark | R02, R03, R04 | A protocol, B measurement |
| R07 | How do lighting, glare, distance, angles, occlusion, similar packaging, duplicates and unfamiliar products affect the whole method? | [Robustness](07-robustness.md) and failure-case catalogue | R04–R06 | B |
| R08 | Which application stack, ingestion pipeline, storage scheme and notification mechanism best fit the approved workflow and deployment device? | [System architecture](08-architecture.md), architecture decision records | R01, R04 | A framing, B confirmation |
| R09 | Can the dashboard present trustworthy observations, historical reports, and low-stock notifications with acceptable task time, usability and data integrity? | [Dashboard and operations](09-dashboard-operations.md), workflow tests | R05, R06, R08 | B |
| R10 | Can the system be deployed, maintained and operated affordably, securely and reproducibly under real-store conditions? | [Deployment and governance](10-deployment.md), cost estimate, license matrix and runbook | R02, R03, R04, R08 | B |
| R11 | Does an end-to-end supervised pilot meet the agreed acceptance criteria compared with manual shelf inspection? | [Pilot validation](11-pilot-validation.md), results and go/no-go report | R05–R10 | B |
| R12 | What implementation decisions are justified by the evidence? | [Final synthesis](12-synthesis.md), traceability, backlog and remaining risks | R01–R11 or the documented blocker set | A and B |
| R13 | Can a detector be trained reproducibly on free remote hardware, without buying capacity and without a local build, and can a run survive the provider's session limit? | [Training infrastructure](13-training-infrastructure.md), `training/kaggle/`, D08 | R03, R04 | A |
| R14 | What do a licence-clean detector and the counting/slot contracts actually measure on real hardware and rendered scenes? | [Measured benchmarks](14-benchmarks.md), `benchmarks/`, `assets/benchmark-cpu/` | R03, R04, R13 | A |
| R15 | Can the approved features be assembled into one runnable pipeline whose parts stay independent and whose honesty rules hold under real wiring? | [Prototype](15-prototype.md), `shelfsense/`, `tests/` | R05, R06, R14 | A |
| R16 | Does a usable already-trained retail model exist — downloadable weights, permissive licence, accuracy that survives a different store — or must we fine-tune? | [Pretrained retail models](16-pretrained-retail-models.md), `benchmarks/run_pretrained_retail.py`, `.github/workflows/pretrained-retail.yml` | R03, R04, R13, R14 | A |
| R17 | How are images and video acquired, sampled and merged so that one product is counted once, for uploads now and CCTV later? | [Camera and video capture](17-camera-video-capture.md), `shelfsense/video.py`, `benchmarks/run_video_poc.py` | R05, R14, R15 | A (B for hardware) |
| R18 | Do complete shelf-monitoring products exist, and which parts can be reused legally instead of rebuilt? | [Existing systems](18-existing-systems.md) | R01, R04 | A |
| R19 | Which frontend, backend, database, runtime and hosting arrangement is the simplest that satisfies CORE.md? | [Stack and deployment](19-stack-and-deployment.md), `benchmarks/run_runtime_comparison.py` | R08, R10, R14, R15 | A |
| R20 | Do the pieces work together on real shelf images and on video, and what breaks? | [Feasibility results](20-feasibility-results.md) | R14, R15, R16, R17, R19 | A |
| R21 | What is the final implementation-ready recommendation, and are we ready to build? | [Final recommendation](21-final-recommendation.md) | R16–R20 | A |
| R22 | With training data held constant, is YOLO or DETR the better retail detector, and can it ship? | [YOLO versus DETR](22-yolo-vs-detr.md), [pre-registered protocol](22-yolo-vs-detr-plan.md), `benchmarks/run_yolo_vs_detr.py`, `.github/workflows/yolo-vs-detr.yml` | R04, R13, R16, R20, R21 | A (B blocked: GPU) |

R13–R15 were added during execution (revision 2.1): R00–R12 assumed a training route that did not exist, and the counting and slot contracts had no executable form to measure. They add no scope, only the means to test what was already approved.

R16–R21 were added in revision 2.2. They exist because the brief asks the cheapest question first — can an existing model and existing components do the job — and because R08 and R10 left storage, framework and hosting undecided. They add no product scope: every recommendation is constrained by CORE.md, and live CCTV remains future scope (D12).

The study links are created as research is completed; [README.md](README.md) is the authoritative index of what exists and [blocked-work-packages.md](blocked-work-packages.md) records the packages whose blocking input is missing. R01 must run before any reuse or architecture decision is made.

## 4. Evidence discovery and review protocol

### 4.1 Search strategy

1. Check this repository, Git history, research index and prior decisions. Reuse valid findings and explicitly identify missing evidence.
2. Search GitHub first for working implementations. Search titles, README, issues, commits, license, releases, tests and source code; record repository, commit SHA, date, setup path and whether a demo runs.
3. Search Google Scholar, Semantic Scholar, CVF Open Access, arXiv and relevant IEEE/ACM sources for papers. Use official dataset/model documentation and vendor product pages for implementation and deployment details. Include primary sources when possible.
4. Follow references and citations from strong sources, conduct targeted searches for opposing results and log inaccessible or non-working candidates.
5. Set search cutoff to the date of each research run. Start with work since 2018, retain older foundational methods when relevant, and search newer releases before selecting a model. Stop a topic after answering its question with credible evidence or after two successive targeted search rounds produce no new material findings; record limitations.

Seed queries (adapt syntax for each source):

- "retail shelf monitoring" AND ("YOLO" OR "object detection" OR "product recognition")
- ("SKU recognition" OR "fine-grained retail recognition") AND ("dataset" OR "shelf image")
- ("shelf gap" OR "on-shelf availability" OR "empty facing") AND ("computer vision" OR "planogram")
- "planogram compliance" AND ("product placement" OR "shelf image")
- ("dense object detection" OR "small object detection") AND ("occlusion" OR "NMS" OR "tiling")
- "retail product counting" AND ("video" OR "tracking" OR "duplicate")
- ("YOLO inference" OR "object detection deployment") AND ("CPU" OR "ONNX" OR "OpenVINO")
- "retail shelf monitoring" AND ("dashboard" OR "notification" OR "field evaluation")

### 4.2 Screening and quality

Include studies or repositories relevant to an approved workflow with identifiable provenance and enough information to assess methods. Record even partial implementations if they answer a specific question. Exclude unrelated inventory apps, duplicate records, unfounded claims, inaccessible methods with no useful evidence, and candidates whose reuse or deployment is incompatible with requirements (retain the reason in the log). Do not exclude negative results.

For each candidate score six dimensions 0 (missing), 1 (partial), 2 (clear): problem match, accessible implementation/method, data and split transparency, quantitative evaluation, reproducibility, and license/provenance clarity. Record the individual scores, not just the total. A high score does not override incompatible terms or leakage. Commercial feature claims are not independent accuracy evidence.

Extract: source ID/URL, authors/organization, year, access date, exact version/commit, source type, question, method, feature coverage, data/classes/split, hardware/software versions, metrics and units, limitations, test evidence, license/reuse status and reviewer notes. Deduplicate by DOI or canonical URL and review related versions. Record raw discovery, deduplication, screening, exclusions and inclusion counts. Use a simple flow table inspired by PRISMA rather than implying PRISMA compliance.

**Evidence labels:** published evidence; vendor/repository-reported; independently reproduced; ShelfSense-measured; hypothesis/proposal; unknown. In `evidence.csv` the stored values are `published`, `repository-reported`, `independently-reproduced`, `shelfsense-measured`, `hypothesis` and `unknown`. Keep these explicit in every study. No performance claim is transferable without matching task, data and test conditions.

### 4.3 Search and extraction records

`search-log.csv` holds one row per query per source: query text, source, date, results returned, screened, excluded, reasons and the resulting study. `evidence.csv` holds one row per included source with the extraction fields above plus the six quality scores. Both are committed with each study; [schemas/](schemas/) defines the columns and the CI job in R00 rejects rows that do not parse. A study that cites a source must have a matching `evidence.csv` row, and a source that could not be read is recorded as excluded with the reason rather than omitted.

## 5. Real-store study design and datasets

### 5.1 Establish ground truth

With store permission, choose a manageable set of actual SKUs and shelves, including similar-looking variants, multiple facings and intentional empty/misplaced states. Initial planning estimate: 10–20 SKUs, 2–3 bays and 300–500 distinct still images across several separate capture sessions. Start with a small pilot to measure annotations per hour; adjust scope based on evidence, coverage and budget. These are proposals, not agreed requirements or statistically guaranteed sample sizes; §7.1 explains why they cannot support per-class AP with tight intervals.

Record SKU ID, product name/variant, reference images, packaging version, shelf/bay/row/slot identifiers, expected SKU and capacity/facings, actual visible boxes/classes, slot occupancy, visibility/occlusion, capture session, device, resolution, angle, lighting and date. Explore public candidate datasets such as SKU-110K for generic dense detection and fine-grained retail datasets for identity; verify actual annotation format and license before download or training. Obtain private store photos for local-domain evaluation when public data cannot represent the selected products.

Define the operational unit of count before labeling, because a dense shelf has several plausible units:

- **Visible facing**: one front-facing product surface that can be seen. This is the default unit, matching what a camera can actually observe.
- Products stacked behind a front facing, products lying behind other products, or stock visible only as a sliver are **not** counted as additional units; the slot is annotated as occupied with an unknown depth.
- A row of identical products at an oblique angle counts the distinct visible fronts, not the number of detected boxes if boxes merge.

Annotate unknown or ambiguous products as such, and use separate states for occupied, empty, misplaced, obstructed and not assessable slots. A missed bounding box is not automatically proof of an empty slot.

Create a labeling guide with positive/negative examples and corner cases. Independently review a stratified subset (proposed 10–20%) with a second annotator when available; document disagreements and adjudicate before freezing test labels. Report the agreement statistic explicitly: Cohen's kappa for slot state, and IoU-matched counting agreement at IoU >= 0.5 for boxes, plus the raw disagreement count. Do not report a bare percentage of agreement as if it were chance-corrected.

### 5.2 Split and governance

- Start with grouped train/validation/test splits (e.g. 70/15/15), by capture session and shelf/bay as feasible, not randomly by frames from the same video. Maintain class coverage and record which generalization setting is being tested. If possible, keep a later real-store session entirely separate for pilot evaluation.
- Keep validation for hyperparameters and operating thresholds; freeze test set, configurations and metrics before test evaluation. Use official public splits for public benchmark comparisons. Check duplicate and near-duplicate images across splits and sources.
- Report per-SKU and per-condition sample counts, not only aggregate counts. Reserve difficult conditions for stratified analysis; small subgroups must be labeled exploratory.
- Document dataset origin, permission, version, checksums, label format, class mapping and sharing rules. Never commit private photos, faces, credentials or confidential inventory to the public repository or artifacts. Store only approved non-identifiable examples, aggregate results and manifest templates; keep sensitive material on approved restricted storage.
- If no permission or sufficient ground truth is available, stop real-store claims and report a constrained public-data prototype instead.

## 6. Model, count and shelf-layout experiments

### 6.1 Baselines and controlled comparison

Choose candidates after R01/R03: generic pretrained detector as a baseline, a fine-tuned lightweight detector, a larger comparison model if training resources allow, and a detect-then-classify approach only if evidence shows direct SKU detection insufficient. The first baseline that does not contain target SKUs is a sanity check, not an expected viable SKU classifier.

Include two degenerate baselines so that every metric has a floor and a ceiling: always-predict-occupied for slots and always-predict-zero for gaps. A model that does not beat them on the same test data has produced no useful signal, whatever its mAP.

Candidate selection is licence-gated before it is accuracy-gated (§9.1). The verified position at revision 2:

| Candidate | Framework licence | Note |
|---|---|---|
| Ultralytics YOLOv8 / YOLO11 | AGPL-3.0 | What all three reference repositories use. Network-served use of modified code triggers source disclosure, so treat as unusable for a closed retail dashboard unless the owner buys a commercial licence. |
| YOLOv9, YOLOv7, YOLOv6 | GPL-3.0 | Same objection as AGPL for a proprietary product. |
| YOLOX, RT-DETR, RF-DETR, MMDetection, NanoDet | Apache-2.0 | Viable default family if the owner does not want a permissive-licence exception. |

Every run must record the exact licence and version of the framework and weights, because weights inherit the licence of their training code. Do not mix AGPL-trained weights into an Apache-2.0 deployment.

Compare the same data splits, class definitions, image size, augmentation policy, training budget, test evaluator, hardware and batch size; disclose deviations. Pin the environment (image digest plus lockfile) and record model/weight hashes, package versions, random seed, optimizer, training schedule, augmentation, confidence/NMS thresholds, maximum detections, image size, runtime and device. `max_det` is a known trap on dense shelves: a published SKU-110K report shows validation recall falling from 0.886 to 0.620 when `max_det` drops from the raised cap to 100, so sweep it on validation instead of leaving the default. Begin with low-cost small-model runs; use 3 seeds for shortlisted models when affordable, or label single-run variance as unknown. Compare input resolution, cropping/tiling, threshold/NMS tuning and maximum-detection limits only where justified by validation failures. Use validation to choose configurations and thresholds; never optimize on test.

Run the smallest experiments first and maintain an ablation table. Evaluate direct detection and, if needed, two-stage SKU classification on the same fine-grained ground truth. Include unknown/near-identical variants and unreadable packaging; measure false matches and the cost of rejecting uncertain observations. Analyze false negatives, false positives, localization errors, merged/duplicate detections, class confusion and missed tiny instances. All training runs execute on remote runners (§9); a run produced on a local machine is exploratory and must be labelled as such rather than reported as a build.

### 6.2 Product counts and uploaded videos

Start with per-image class counts from accepted detections and compare them against manual visible counts. Test per-row/slot counts where relevant. For uploaded clips, decide in advance whether the stored result is a timestamped snapshot or a representative stable count, and record that choice as a decision rather than leaving it to implementation. Never sum successive frame counts as inventory.

Video output needs its own metrics, because a clip can be right at one frame and wrong overall:

- count stability: number of distinct reported counts per clip, and the size of the largest step change;
- timestamp error of the chosen snapshot against a manually annotated timestamp, in seconds;
- frame coverage: proportion of sampled frames whose result was accepted rather than rejected as occluded or unreliable;
- duplicate suppression: reported count vs hand-count on clips that revisit the same shelf twice.

Reject or mark occluded/unreliable views. Distinguish expected empty shelves from failed analysis. Validate repeated uploads, identical clips and partial views.

### 6.3 Empty spaces and misplaced products

Compare simple configured shelf regions/slot polygons with row geometry and product box-based gap rules. Prefer explicit expected SKU and slot boundaries when available; assess whether angle rectification or row inference is needed. Evaluate with independent human-confirmed slot labels, not pseudo-labels derived from the same detector or gap rule. Test partially cropped edges, normal spacing, mixed sizes, deliberately empty slots, adjacent misplaced products and obstruction. If a whole shelf is hidden or layout is missing, return not assessable rather than an unsupported conclusion.

Prior evidence sets expectations for box-derived gap rules. In a published SKU-110K study, the same row and gap rules applied to annotated boxes produce a plausible-looking reference (14,459 gaps) and the detector reproduces it at F1 0.597, yet a 25-photo hand audit finds only 41 of 152 flagged gaps are genuinely empty slots, a precision of 27%. Failures cluster in glass cooler doors, steeply angled stacked boxes, thin overlapping facing packs, and signage or clip strips in front of the shelf. Empty space at the left or right edge of the photo is invisible to interior-gap rules. Two consequences for this plan: slot truth must come from a planogram or human slot annotation, and an interior-gap method alone is a triage signal, not a stock statement.

### 6.4 Robustness matrix

Build a test grid across typical and adverse lighting (glare, shadows), viewing angle (front and oblique), distance/resolution, density, occlusion level, packaging similarity, unknown SKU, incomplete framing, shelf layout changes and stale product reference data. Capture representative real conditions, supplement with clearly labeled synthetic transformations, and report results separately. Test interactions where likely important (e.g. small products plus glare). Register error examples by cause and severity; propose recapture/manual verification for failure conditions.

## 7. Metrics and acceptance protocol

All threshold values below are **starting proposals for discussion with the retailer**; freeze definitive criteria after R02 and before final testing. Measure confidence intervals or raw denominators where practical, report worst meaningful subgroup, and do not claim production readiness from a small homogeneous sample.

| Task | Primary metric / definition | Proposed starting target or decision |
|---|---|---|
| Product detection | mAP@0.50:0.95 as the deciding headline metric; report mAP@0.50 alongside it for comparability with published work; class-aware precision/recall at a validation-selected threshold; per-class AP | Compare baseline and selected model; aim precision and recall at least 0.85 on in-domain test. Report both mAP figures; decide on mAP@0.50:0.95 because mAP@0.50 hides loose boxes that merge neighbouring products. |
| SKU identity | Macro-F1 across target SKUs, confusion matrix, unknown false-accept and rejection rates | Aim macro-F1 >= 0.85; agree allowable false identity rate with store. |
| Visible count | Per-image/per-SKU MAE = mean absolute difference; signed bias, RMSE; weighted absolute percentage error where total actual count > 0 | Aim weighted count error <= 10% on valid views; report zero-count errors separately; be at least as good as the always-predict-zero baseline on every reported subgroup. |
| Gap and misplacement | Per-slot precision, recall, F1 separately for empty and misplaced; slot IoU when localizing regions; not-assessable coverage | Aim F1 >= 0.85 each against planogram or human slot truth. Target is staged (§7.1) because a published interior-gap method reaches 27% hand-audited precision; a triage-level interim result (precision >= 0.60 with recall reported) is acceptable only as an explicitly labelled interim stage. |
| Low-stock event | Precision/recall against agreed visible-count threshold, duplicate events, delivery failures, time to notify | Agree threshold per product; aim alert precision >= 0.90; zero duplicate notifications in idempotency tests. |
| Performance | p50/p95 wall-clock latency from upload to persisted result, throughput, peak RAM/VRAM, model size, CPU/GPU utilization | Initially aim p95 <= 5 s for a representative single image if feasible on selected hardware; establish separate clip size/duration limit and SLA. |
| Reliability | Successful valid jobs, corrupt input handling, timeout/retry, persistence, stale/unknown-state handling, restart recovery | All defined deterministic contract tests pass; report observed completion rate in pilot. |
| Workflow | Manual vs assisted time per shelf, task success, corrections, usability observations | Aim reduced median inspection time without unacceptable loss of accuracy; agree tolerance after manual baseline. |

Use one-to-one IoU matching for detector evaluation and pin the evaluator version plus the IoU and confidence conventions. Evaluate slot findings on ground-truth slot IDs or documented region matching, and count metrics on the same units for both reference and predictions. No test leakage, repeated threshold tuning or cherry-picked screenshots. Report raw outcome counts alongside percentages.

### 7.1 Sample size, exclusions and decision rule

Three omissions in revision 1 are fixed here.

**Sample size.** Precision on a metric with n independent trials has a 95% Wilson interval of roughly ±9 points at n=100, ±14 at n=40 and ±20 at n=25. With 300–500 images over 10–20 SKUs, per-class AP rests on a few dozen instances per class, so per-class AP will have wide intervals and is reported as descriptive only. Slot-level metrics can reach the intended precision because each image contributes multiple slots; count them, not the parent images. Bootstrap confidence intervals resample by capture session and shelf, never by frame. If an interval is too wide to separate a candidate from its baseline, the honest conclusion is "inconclusive", not "meets target".

**Pre-registered exclusions.** Before test scoring, write down which inputs count as valid views: minimum product size in pixels, maximum blur, maximum occlusion before a slot becomes not assessable, and whether an image with fewer than N detections is treated as absent or as unreadable. Apply the rule mechanically and report both the assessable count and the total attempted count. Adding an exclusion after seeing results invalidates that metric.

**Decision rule.** For each metric, decide before testing what happens if the target is missed. The allowed outcomes are: accept the measured value with a documented gap and a follow-up plan; narrow scope inside CORE.md; or stop. Lowering a threshold after seeing test results is not an allowed outcome, and is a protocol violation to be recorded if it happens.

## 8. Architecture and operational research

Compare candidate stacks rather than choosing prematurely. Investigate Python inference service (e.g. FastAPI or Flask), web UI options (e.g. React/Vite), database options (SQLite vs PostgreSQL), storage and job processing choices. Verify maintenance/licensing, deployment complexity, resource usage, failure recovery, privacy and integration suitability. Use a weighted decision matrix agreed with the owner; feasibility, rights and reliability are hard gates. Select the simplest stack meeting the observed requirements.

Investigate the end-to-end pipeline: validated upload -> decode/preprocess -> model inference -> product/slot analysis -> explicit status and counts -> persistent observation -> low-stock rule -> dashboard/history. Define reference entities (product/SKU, expected layout, shelf, input, job, detection, observation, notification), field units, timestamps, model/layout versions and provenance so historical observations remain interpretable.

Research upload file type/size/duration constraints, duplicate detection, corrupted media, queueing if needed, interruption/retry, idempotency, atomic result saves, pagination and storage retention. Prevent unsupported input from replacing the last verified shelf state. Evaluate threshold behavior, deduplication and alert delivery with test recipients, including recovery and partial failures.

Prototype dashboard tasks for product management, image/video upload, outcome review, finding empty/misplaced slots, interpreting observed low stock, history and analytics. Validate labels differentiate measured visible quantity vs unknown actual stock. Compare manual inspection time with assisted workflow including correction and failed jobs. No new user-facing feature is approved by this plan.

## 9. Deployment, security, licensing and costs

- Confirm the actual retail deployment environment, CPU/GPU, RAM, connection, device resolution, privacy expectations and operator workflow. Compare local deployment with a suitable hosted backend where appropriate; account for upload bandwidth and storage.
- Benchmark on the eventual target or equivalent hardware with fixed inputs, cold and warm runs, fixed repeats (proposed >=30), batch size 1 where relevant, and full preprocessing/inference/postprocessing timings. Do not extrapolate cloud GPU latency to a store CPU. Compare native and exported runtimes only when supported and accuracy parity is measured.
- Inventory costs: collection and labeling time, compute/training hours, hosting/storage, bandwidth, maintenance and licensing. Label assumptions, date, currency and recurring vs one-time costs.
- Verify license and provenance for repository code, model framework, weights, datasets, example imagery and annotations separately. Treat unclear/restricted licenses as no-reuse until checked. Check proposed store use and distribution model against current vendor terms, and obtain confirmation if needed. A public GitHub source alone does not prove all asset or model use is permitted.
- Threat-model uploaded media and stored retailer data: validate file headers and limits, safe file names/storage paths, restricted access, least privilege, secret management, logs without confidential data, backups/restoration and retention/deletion. Obtain permission for images and remove identifying details; never make retail data public by default.
- Identify CI runner resources and costs before GPU training. Follow AGENTS.md: official builds, research builds and releases run remotely via GitHub Actions. GitHub-hosted standard runners have no GPU; GPU-powered larger runners exist only on paid Team or Enterprise plans and are not enabled for this repository, and self-hosted runners would need an owner-provided machine. GPU training therefore needs an explicit owner decision on plan upgrade, purchased runner minutes or external training service. Until that decision exists, training is blocked and recorded as such. If a needed GPU, private dataset or budget is unavailable, record the blocker and seek owner approval rather than silently buying resources, publishing sensitive artifacts or compiling on the owner's laptop. Owner-authorized target-device manual validation remains separate from CI success.

### 9.1 Licensing hard gates

Licensing is the one requirement that can end a candidate regardless of accuracy. The verified position on 2026-12-29, with sources in [01-existing-solutions.md](01-existing-solutions.md) and [03-datasets.md](03-datasets.md):

| Asset | Verified terms | Consequence |
|---|---|---|
| SKU-110K dataset | "exclusive use by the recipient and solely for academic and non-commercial purposes" (official README) | Usable for research baselines and prototype evaluation. Not usable to train or validate a model deployed for a retailer. Any prototype trained on it must be labelled non-commercial. |
| RPC dataset | CC BY-NC-SA 4.0 (official project page) | Same restriction, plus share-alike. Checkout imagery, not shelf imagery. |
| Ultralytics YOLO (v8, YOLO11) | AGPL-3.0 | A network-served dashboard built on modified Ultralytics code must offer source to users. Acceptable only with an owner decision or a commercial licence. |
| YOLOv9 / v7 / v6 | GPL-3.0 | Same objection as AGPL. |
| YOLOX, RT-DETR, RF-DETR, MMDetection, NanoDet | Apache-2.0 | Default candidates for a closed product. |
| The three reference repositories | no licence file (2 of 3) | No reuse of code or weights. Ideas and interface patterns only, unless the author grants permission in writing. |

A gate is passed for a candidate only when the code, weights, framework and every dataset used to train it have a recorded, compatible licence. "Findable on GitHub" is not a licence.

## 10. Pilot and final implementation readiness

Use the agreed store and capture protocol. Establish a manual baseline on representative shelves with the same snapshot and truth definition. Freeze the model, thresholds, layout version and acceptance criteria before the supervised pilot. Compare assisted and manual inspection using counterbalanced task order where possible, record time, errors, corrections, coverage, alert outcomes, operational failures and staff feedback. Keep observations advisory; manual verification is required for uncertain status. Conduct fresh-session retest after any change that followed inspection of the original test results.

The final pilot package must separate public-benchmark, local held-out and real-store results. Include limitations, confidence and conditions, failure analysis, unresolved issues and recommendations. No claim of improved real inventory accuracy, sales or automated store operation without direct supporting evidence.

**Decision gates**

| Gate | Required evidence |
|---|---|
| G0 — Toolchain ready | R00 complete; pinned environment, manifest schemas, search and evidence logs, and the research CI check passing on a pushed commit. |
| G1 — Research baseline | R01 and either R02 or a recorded R02 blocker; approved scope, existing alternatives, data access decision and real-store acceptance questions documented. Track A may proceed past G1 with a public-data-only scope explicitly recorded. |
| G2 — Data ready | R03 complete; permissions, labels, leakage-safe split, licence compatibility and independent ground truth verified. |
| G3 — Technical viability | R04–R07 complete; benchmarked candidate meets agreed detector/count/layout requirements or documented fallback is accepted. |
| G4 — Implementation decision | R08–R10 complete; selected architecture, workflow, licenses, privacy, deployment resource budget and test contracts recorded. |
| G5 — Pilot readiness | A minimal integrated validation build has passed remote CI and deterministic tests; deployment target and pilot protocol are approved. |
| G6 — Go/no-go | R11/R12 complete; real-store evidence evaluated against agreed thresholds and owner explicitly approves production rollout. |

A gate may also be closed as **blocked** with a named missing input and the owner who must supply it. Blocked is a recorded outcome, not a pass: no downstream claim that depends on the gate may be made. In particular, no real-store accuracy, shelf-availability or notification-delivery claim exists until G3–G6 are genuinely cleared.

An exploratory prototype is allowed before G4 only to resolve a research question, not as an excuse to build the complete application prematurely. Failed gates require targeted study, a reduced feasible scope within CORE.md, or explicit owner decision. Do not quietly lower acceptance thresholds after seeing test results.

## 11. Execution sequence and deliverables

Indicative schedule, adjustable for data access and compute availability. Track A runs first and alone when the store is not yet available; Track B items are marked (B).

| Research sprint | Work | Completion evidence |
|---|---|---|
| 1 | R00, R01, R03 | Toolchain and CI check passing, review matrix, dataset and licence audit |
| 2 | R02 (B), R04 on public data | Store workflow and frozen initial requirements, or a recorded R02 blocker; detector baseline on public data |
| 3 | R05, R06 protocol; R08 framing | Counting and slot protocol design, preliminary architecture framing (no ADR decided before R04 evidence) |
| 4 | R04–R07 on store data (B) | Controlled detector, count and slot benchmarks on retailer SKUs |
| 5 | R08–R10 (B) | ADRs, dashboard tests, deployment feasibility and safety review |
| 6 | R11–R12 (B), plus R12 Track A synthesis | Supervised pilot evidence, final recommendation and prioritized implementation backlog |

R08 is deliberately not started as a decision before R04 supplies detector evidence; sprint 3 only records framing and open questions, which fixes the revision 1 ordering error. Each sprint is a checkpoint, not a fixed calendar promise. Research may revisit previous packages when new evidence appears. Keep this plan updated if dependencies or decisions change.

### Documentation and reproducibility

Repository artifacts, and their current state:

| Artifact | Purpose | State |
|---|---|---|
| `docs/research/PLAN.md` | This protocol | revision 2 |
| `docs/research/README.md` | Index: what exists, what is blocked, gate status | maintained |
| `docs/research/studies/_TEMPLATE.md` | Required shape of every study | present |
| `docs/research/0*-*.md` | Numbered studies | created as each package completes |
| `docs/research/blocked-work-packages.md` | Missing inputs per blocked package | maintained |
| `docs/research/evidence.csv` | One row per included source, with quality scores | schema in `schemas/` |
| `docs/research/search-log.csv` | One row per query per source | schema in `schemas/` |
| `docs/research/experiments.csv` | Experiment ID, question, config, versions, environment, results, artifacts, limitations | schema in `schemas/` |
| `docs/research/decisions.md` | Accepted/rejected choices, alternatives, evidence, **owner and date** | maintained |
| `docs/research/risks.md` | Risk register with owner, trigger and mitigation | maintained |
| `docs/research/schemas/` | Column definitions for the CSVs and the dataset/planogram manifest | present |
| `docs/research/assets/<study>/` | Permitted summaries, charts, diagrams, error examples with captions and sources | created with studies |
| `.github/workflows/research-checks.yml` | Remote validation of the above | passing |

Every open decision carries an owner and a needed-by date in `decisions.md`; a decision without an owner is not a decision but an unresolved question. Every study follows `studies/_TEMPLATE.md`: question, prior work, search method, evidence and quality, hypothesis and baseline, procedure, results with units and conditions, limitations, decision, remaining questions, sources, reproducibility pointers. Save raw shareable aggregate results; commit findings and links after each research task. For every failed experiment, retain its conditions and failure reason. Review traceability from CORE.md requirements to tests and decisions before implementation planning.

## 12. Sources consulted for this protocol

The following were used for the methodology and the candidate scan, and were fetched and checked on 2026-12-29. Link to original materials rather than redistributing them. Verify exact reuse terms at the selected commit/version before copying any code, dataset, weights or illustrations. Full extraction rows are in `evidence.csv`; candidate detail is in [01-existing-solutions.md](01-existing-solutions.md).

1. Kitchenham, B., and Charters, S. (2007). *Guidelines for Performing Systematic Literature Reviews in Software Engineering*, EBSE-2007-01, v2.3. [Technical report][1]. Copyright indicated in report; link only.
2. PRISMA 2020. [Statement and checklist][2]; [flow diagram](https://www.prisma-statement.org/prisma-2020-flow-diagram). Adapted reporting principles; flow diagram templates are CC BY 4.0.
3. [riashah1204, Retail Shelf Object Detector][3]. Inspected at commit `b7db9442` (2026-03-30). **No licence file**; last commit removes weights from tracking. Not reproducible, not reusable.
4. [mzeshanqaisar, Smart Retail Inventory Monitoring][4]. Inspected at commit `5ab71b66` (2026-07-22). **No licence file.** Implements a visible-stock vs billing-owned actual-stock split and a blocked-view freeze.
5. [AbhayJuloori, Shelf Gap Detection][5]. Inspected at commit `bb7b55bc` (2026-11-05). Code MIT; data SKU-110K non-commercial. Reports test mAP@0.50:0.95 = 0.608, box-derived gap F1 0.597 and 27% hand-audited gap precision.
6. Goldman et al. (2019). *Precise Detection in Densely Packed Scenes*, CVPR. [Paper][6]; [arXiv 1904.00853](https://arxiv.org/abs/1904.00853); [dataset repository](https://github.com/eg4000/SKU110K_CVPR19). Deployed version requires JavaScript and may block scripted clients, so the arXiv copy is the practical citation. Dataset README restricts use to academic, non-commercial purposes.
7. Ultralytics. [SKU-110K dataset documentation][7]. Dataset exposes a generic object class, not named SKUs.
8. Ultralytics. [YOLO performance metrics][8]. Use version-pinned evaluation conventions.
9. Ultralytics. [Benchmark mode][9]. Use matched comparison conditions and actual target hardware.
10. Ultralytics. [Licensing guidance][10]; [framework repository](https://github.com/ultralytics/ultralytics) verified AGPL-3.0. Vendor terms are a selection constraint, not a detail to resolve after selection.

[1]: https://www.cin.ufpe.br/~in1037/leitura/kitchenham2007guidelines.pdf
[2]: https://www.prisma-statement.org/prisma-2020
[3]: https://github.com/riashah1204/Retail-Shelf-Object-Detection-with-YOLOv8
[4]: https://github.com/mzeshanqaisar/Smart-Retail-Inventory-Monitoring-Using-Computer-Vision
[5]: https://github.com/AbhayJuloori/shelf-gap-detection-yolov8-sku110k
[6]: https://openaccess.thecvf.com/content_CVPR_2019/papers/Goldman_Precise_Detection_in_Densely_Packed_Scenes_CVPR_2019_paper.pdf
[7]: https://docs.ultralytics.com/datasets/detect/sku-110k
[8]: https://docs.ultralytics.com/guides/yolo-performance-metrics
[9]: https://docs.ultralytics.com/modes/benchmark
[10]: https://www.ultralytics.com/license

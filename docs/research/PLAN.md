# ShelfSense — Research Plan

**Status:** Proposed research protocol; not a completed research report.  
**Scope:** [CORE.md](../../CORE.md) · **Working rules:** [AGENTS.md](../../AGENTS.md)  
**Prepared:** 2026-12-29

## 1. Purpose and boundaries

Determine the most reliable, feasible and reproducible implementation of the approved ShelfSense system for an actual retail environment. Research is meant to reduce engineering and deployment risk, not expand the feature set. A functioning existing solution is useful evidence, not a reason to invent new features.

In scope: predefined product detection in shelf images and uploaded videos, visible product counts, empty shelf areas, misplaced products relative to a predefined arrangement, product management, web dashboard, durable analysis history, inventory insights, low-stock notifications and visual analytics.

Out of scope for this research: live continuous camera monitoring, multi-store management, predictive inventory, POS integration, autonomous purchasing and tracking customers. The first three remain future scope as stated in CORE.md. No target store, SKU list, camera, compute budget, stack or production acceptance thresholds have yet been selected. Record those as open decisions.

**Important measurement boundary:** a camera observes visible product instances/facings, not quantities hidden behind them, backroom stock or sales. Display and evaluate shelf-visible counts as such. Unknown, obstructed or failed observations must not silently become zero stock.

## 2. Preliminary methodology research

The protocol adapts the software engineering literature-review process of Kitchenham and Charters [1] and transparent search/screening reporting from PRISMA [2]. It combines a targeted evidence review with engineering benchmarks and a supervised real-store pilot. It is a rapid, reproducible review, not a claim to have completed a formal systematic review or meta-analysis.

A small GitHub-first scan has already identified three relevant repositories:

| Candidate | README indicates | Follow-up |
|---|---|---|
| [Retail-Shelf-Object-Detection-with-YOLOv8][3] | Upload/live input, trained YOLOv8, item counts, Gradio | Verify weights, class taxonomy, license, metrics and reproducibility. |
| [Smart-Retail-Inventory-Monitoring][4] | React, FastAPI, OpenCV, SQLite, separation of visible and actual stock | Inspect code, data and stability logic; consider only upload-mode ideas within scope. |
| [shelf-gap-detection-yolov8-sku110k][5] | Dense-product detector, row grouping, gap rules, validation and manual gap audit | Examine whether ground truth represents genuinely empty slots, not merely gaps between detected boxes. |

These are repository self-reports; code, models, licenses, runtimes and results have not yet been independently validated. Do not directly copy their code without permission and compatible terms. Record exact commits examined during the full review.

The SKU-110K paper establishes dense shelf detection as a useful benchmark [6], but its commonly distributed YOLO dataset supplies one object class rather than named SKU classes [7]. It cannot alone validate SKU identity or planogram compliance. Model metrics and fair hardware comparisons should follow version-pinned evaluator procedures [8,9]. Licensing is a deployment gate, not an afterthought; confirm exact code, weights and dataset terms for retail operation, including vendor licensing guidance [10].

## 3. Research questions and work packages

Each package must produce the linked study, evidence table, decision and unresolved questions. Use the dependencies to sequence research. Do not build a full feature just to research it; implement only minimal disposable or reusable experiments needed to test an uncertain assumption.

| ID | Question and investigation | Deliverable | Depends on |
|---|---|---|---|
| R01 | What existing GitHub, academic and commercial systems already solve the approved problem? What works, what fails, what can be legally reused? | [Existing solutions](01-existing-solutions.md) and comparison matrix | — |
| R02 | What does the intended retailer actually need from a shelf inspection? Measure current manual workflow, camera distances, expected arrangement, product turnover and acceptable error/response time. | [Field requirements](02-field-requirements.md) and capture protocol | R01 can run in parallel |
| R03 | Which public and store-specific datasets support localization, SKU identity, counts and layout ground truth? Compare data rights, domain coverage and annotation costs. | [Datasets and annotation](03-datasets.md), data dictionary and split manifest | R01, R02 |
| R04 | Which YOLO family/scales and inference configurations provide the best detection/identification trade-off within licensing and compute constraints? | [Detector selection](04-detector-selection.md), baseline and benchmark | R03 |
| R05 | How can visible per-SKU counts and video snapshot summaries be estimated without double counting or claiming hidden stock? | [Counting](05-counting.md), error analysis and aggregation contract | R03, R04 |
| R06 | How can the system reliably determine gaps and misplaced products relative to expected shelf geometry, including obstruction and partial framing? | [Shelf arrangement](06-shelf-arrangement.md), annotated slot benchmark | R02, R03, R04 |
| R07 | How do lighting, glare, distance, angles, occlusion, similar packaging, duplicates and unfamiliar products affect the whole method? | [Robustness](07-robustness.md) and failure-case catalogue | R04–R06 |
| R08 | Which application stack, ingestion pipeline, storage scheme and notification mechanism best fit the approved workflow and deployment device? | [System architecture](08-architecture.md), architecture decision records | R01, R02, R04; can be refined alongside R05–R07 |
| R09 | Can the dashboard present trustworthy observations, historical reports, and low-stock notifications with acceptable task time, usability and data integrity? | [Dashboard and operations](09-dashboard-operations.md), workflow tests | R05, R06, R08 |
| R10 | Can the system be deployed, maintained and operated affordably, securely and reproducibly under real-store conditions? | [Deployment and governance](10-deployment.md), cost estimate, license matrix and runbook | R02, R03, R04, R08 |
| R11 | Does an end-to-end supervised pilot meet the agreed acceptance criteria compared with manual shelf inspection? | [Pilot validation](11-pilot-validation.md), results and go/no-go report | R05–R10 |
| R12 | What implementation decisions are justified by the evidence? | [Final synthesis](12-synthesis.md), traceability, backlog and remaining risks | R01–R11 |

The links above are **planned study paths**, not existing documents. Create them as research is completed. R01 must run first before any reuse or architecture decision is made.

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

**Evidence labels:** published evidence; vendor/repository-reported; independently reproduced; ShelfSense-measured; hypothesis/proposal; unknown. Keep these explicit in every study. No performance claim is transferable without matching task, data and test conditions.

## 5. Real-store study design and datasets

### 5.1 Establish ground truth

With store permission, choose a manageable set of actual SKUs and shelves, including similar-looking variants, multiple facings and intentional empty/misplaced states. Initial planning estimate: 10–20 SKUs, 2–3 bays and 300–500 distinct still images across several separate capture sessions. Start with a small pilot to measure annotations per hour; adjust scope based on evidence, coverage and budget. These are proposals, not agreed requirements or statistically guaranteed sample sizes.

Record SKU ID, product name/variant, reference images, packaging version, shelf/bay/row/slot identifiers, expected SKU and capacity/facings, actual visible boxes/classes, slot occupancy, visibility/occlusion, capture session, device, resolution, angle, lighting and date. Explore public candidate datasets such as SKU-110K for generic dense detection and fine-grained retail datasets for identity; verify actual annotation format and license before download or training. Obtain private store photos for local-domain evaluation when public data cannot represent the selected products.

Define the operational unit of count (visible item or visible facing) and consistent partial-visibility policy before labeling. Annotate unknown or ambiguous products as such, and use separate states for occupied, empty, misplaced, obstructed and not assessable slots. A missed bounding box is not automatically proof of an empty slot.

Create a labeling guide with positive/negative examples and corner cases. Independently review a stratified subset (proposed 10–20%) with a second annotator when available; document disagreements and adjudicate before freezing test labels. Report class balance, missing labels, agreement and deduplication.

### 5.2 Split and governance

- Start with grouped train/validation/test splits (e.g. 70/15/15), by capture session and shelf/bay as feasible, not randomly by frames from the same video. Maintain class coverage and record which generalization setting is being tested. If possible, keep a later real-store session entirely separate for pilot evaluation.
- Keep validation for hyperparameters and operating thresholds; freeze test set, configurations and metrics before test evaluation. Use official public splits for public benchmark comparisons. Check duplicate and near-duplicate images across splits and sources.
- Report per-SKU and per-condition sample counts, not only aggregate counts. Reserve difficult conditions for stratified analysis; small subgroups must be labeled exploratory.
- Document dataset origin, permission, version, checksums, label format, class mapping and sharing rules. Never commit private photos, faces, credentials or confidential inventory to the public repository or artifacts. Store only approved non-identifiable examples, aggregate results and manifest templates; keep sensitive material on approved restricted storage.
- If no permission or sufficient ground truth is available, stop real-store claims and report a constrained public-data prototype instead.

## 6. Model, count and shelf-layout experiments

### 6.1 Baselines and controlled comparison

Choose candidates after R01/R03: generic pretrained YOLO as a baseline, a fine-tuned lightweight YOLO, a larger comparison model if training resources allow, and a detect-then-classify approach only if evidence shows direct SKU detection insufficient. The first baseline that does not contain target SKUs is a sanity check, not an expected viable SKU classifier.

Compare the same data splits, class definitions, image size, augmentation policy, training budget, test evaluator, hardware and batch size; disclose deviations. Record model/weight hashes, package versions, random seed, optimizer, training schedule, augmentation, confidence/NMS thresholds, maximum detections, image size, runtime and device. Begin with low-cost small-model runs; use 3 seeds for shortlisted models when affordable, or label single-run variance as unknown. Compare input resolution, cropping/tiling, threshold/NMS tuning and maximum-detection limits only where justified by validation failures. Use validation to choose configurations and thresholds; never optimize on test.

Run the smallest experiments first and maintain an ablation table. Evaluate direct detection and, if needed, two-stage SKU classification on the same fine-grained ground truth. Include unknown/near-identical variants and unreadable packaging; measure false matches and the cost of rejecting uncertain observations. Analyze false negatives, false positives, localization errors, merged/duplicate detections, class confusion and missed tiny instances.

### 6.2 Product counts and uploaded videos

Start with per-image class counts from accepted detections, compare against manual visible counts. Test per-row/slot counts where relevant. For uploaded clips, define whether the result is a timestamped snapshot or a representative stable count; test sampled frames and temporal stabilization against manually annotated timestamps. Never sum successive frame counts as inventory. Reject or mark occluded/unreliable views. Distinguish expected empty shelves from failed analysis. Validate repeated uploads, identical clips and partial views.

### 6.3 Empty spaces and misplaced products

Compare simple configured shelf regions/slot polygons with row geometry and product box-based gap rules. Prefer explicit expected SKU and slot boundaries when available; assess whether angle rectification or row inference is needed. Evaluate with independent human-confirmed slot labels, not pseudo-labels derived from the same detector or gap rule. Test partially cropped edges, normal spacing, mixed sizes, deliberately empty slots, adjacent misplaced products and obstruction. If a whole shelf is hidden or layout is missing, return not assessable rather than an unsupported conclusion.

### 6.4 Robustness matrix

Build a test grid across typical and adverse lighting (glare, shadows), viewing angle (front and oblique), distance/resolution, density, occlusion level, packaging similarity, unknown SKU, incomplete framing, shelf layout changes and stale product reference data. Capture representative real conditions, supplement with clearly labeled synthetic transformations, and report results separately. Test interactions where likely important (e.g. small products plus glare). Register error examples by cause and severity; propose recapture/manual verification for failure conditions.

## 7. Metrics and acceptance protocol

All threshold values below are **starting proposals for discussion with the retailer**; freeze definitive criteria after R02 and before final testing. Measure confidence intervals or raw denominators where practical, report worst meaningful subgroup, and do not claim production readiness from a small homogeneous sample.

| Task | Primary metric / definition | Proposed starting target or decision |
|---|---|---|
| Product detection | mAP@0.50:0.95, mAP@0.50; class-aware precision/recall at a validation-selected threshold; per-class AP | Compare baseline and selected model; aim precision and recall at least 0.85 on in-domain test; do not substitute mAP50 for mAP50:95. |
| SKU identity | Macro-F1 across target SKUs, confusion matrix, unknown false-accept and rejection rates | Aim macro-F1 >= 0.85; agree allowable false identity rate with store. |
| Visible count | Per-image/per-SKU MAE = mean absolute difference; signed bias, RMSE; weighted absolute percentage error where total actual count > 0 | Aim weighted count error <= 10% on valid views; report zero-count errors separately. |
| Gap and misplacement | Per-slot precision, recall, F1 separately for empty and misplaced; slot IoU when localizing regions; not-assessable coverage | Aim F1 >= 0.85 each; no validation using predicted-box-derived gap labels as independent truth. |
| Low-stock event | Precision/recall against agreed visible-count threshold, duplicate events, delivery failures, time to notify | Agree threshold per product; aim alert precision >= 0.90; zero duplicate notifications in idempotency tests. |
| Performance | p50/p95 wall-clock latency from upload to persisted result, throughput, peak RAM/VRAM, model size, CPU/GPU utilization | Initially aim p95 <= 5 s for a representative single image if feasible on selected hardware; establish separate clip size/duration limit and SLA. |
| Reliability | Successful valid jobs, corrupt input handling, timeout/retry, persistence, stale/unknown-state handling, restart recovery | All defined deterministic contract tests pass; report observed completion rate in pilot. |
| Workflow | Manual vs assisted time per shelf, task success, corrections, usability observations | Aim reduced median inspection time without unacceptable loss of accuracy; agree tolerance after manual baseline. |

Use one-to-one IoU matching for detector evaluation; pin evaluator and IoU/confidence convention. Evaluate slot findings on ground-truth slot IDs or documented region matching, and count metrics on the same units for both reference and predictions. Report both number of accepted/assessable observations and total attempts so excluding difficult inputs cannot inflate reliability. For confidence intervals, bootstrap by shelf/session when the data support it; avoid treating correlated video frames as independent samples. No test leakage, repeated threshold tuning or cherry-picked screenshots. Report raw outcome counts alongside percentages.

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
- Identify CI runner resources and costs before GPU training. Follow AGENTS.md: official builds, research builds and releases run remotely via GitHub Actions. If a needed GPU, private dataset or budget is unavailable, record the blocker and seek owner approval rather than silently buying resources, publishing sensitive artifacts or compiling on the owner's laptop. Owner-authorized target-device manual validation remains separate from CI success.

## 10. Pilot and final implementation readiness

Use the agreed store and capture protocol. Establish a manual baseline on representative shelves with the same snapshot and truth definition. Freeze the model, thresholds, layout version and acceptance criteria before the supervised pilot. Compare assisted and manual inspection using counterbalanced task order where possible, record time, errors, corrections, coverage, alert outcomes, operational failures and staff feedback. Keep observations advisory; manual verification is required for uncertain status. Conduct fresh-session retest after any change that followed inspection of the original test results.

The final pilot package must separate public-benchmark, local held-out and real-store results. Include limitations, confidence and conditions, failure analysis, unresolved issues and recommendations. No claim of improved real inventory accuracy, sales or automated store operation without direct supporting evidence.

**Decision gates**

| Gate | Required evidence |
|---|---|
| G1 — Research baseline | R01/R02 complete; approved scope, existing alternatives, data access and real-store acceptance questions documented. |
| G2 — Data ready | R03 complete; permissions, labels, leakage-safe split and independent ground truth verified. |
| G3 — Technical viability | R04–R07 complete; benchmarked candidate meets agreed detector/count/layout requirements or documented fallback is accepted. |
| G4 — Implementation decision | R08–R10 complete; selected architecture, workflow, licenses, privacy, deployment resource budget and test contracts recorded. |
| G5 — Pilot readiness | A minimal integrated validation build has passed remote CI and deterministic tests; deployment target and pilot protocol are approved. |
| G6 — Go/no-go | R11/R12 complete; real-store evidence evaluated against agreed thresholds and owner explicitly approves production rollout. |

An exploratory prototype is allowed before G4 only to resolve a research question, not as an excuse to build the complete application prematurely. Failed gates require targeted study, a reduced feasible scope within CORE.md, or explicit owner decision. Do not quietly lower acceptance thresholds after seeing test results.

## 11. Execution sequence and deliverables

Indicative schedule, adjustable for data access and compute availability:

| Research sprint | Work | Completion evidence |
|---|---|---|
| 1 | R01–R02 | Review matrix, store workflow, frozen initial requirements |
| 2 | R03, start R08 | Dataset/license audit, labels, split manifest, candidate architecture |
| 3 | R04–R05 | Controlled detector and visible count benchmarks |
| 4 | R06–R07 | Independently labeled slot experiments, robustness results |
| 5 | R08–R10 | ADRs, dashboard tests, deployment feasibility and safety review |
| 6 | R11–R12 | Supervised pilot evidence, final recommendation and prioritized implementation backlog |

Each sprint is a checkpoint, not a fixed calendar promise. Research may revisit previous packages when new evidence appears. Keep the research plan updated if dependencies or decisions change.

### Documentation and reproducibility

Planned repository artifacts:

- This plan: `docs/research/PLAN.md` (research index and protocol).
- Individual numbered Markdown studies as listed in Section 3.
- `docs/research/evidence.csv`: source extraction and quality records.
- `docs/research/search-log.csv`: queries, sources, dates, counts, screening and exclusions.
- `docs/research/experiments.csv`: experiment ID, question, config, data/model versions, environment, results, artifacts and limitations.
- `docs/research/decisions.md`: accepted/rejected choices, alternatives and evidence.
- `docs/research/assets/<study>/`: permitted data summaries, charts, diagrams and error examples, with captions and sources.
- Version-controlled reproducible research scripts/configs and GitHub Actions workflow definitions as needed. Large permitted model artifacts belong in appropriate artifact storage, not uncontrolled Git history.

These are intended outputs, not claims that files or experimental results already exist. Each study should include: question, prior work, search method, evidence and quality, experimental hypothesis and baseline, procedure, results with units and conditions, limitations, decision, remaining questions, sources and reproducibility pointers. Save raw shareable aggregate results with charts; commit findings and links after each research task. For every failed experiment, retain its conditions and failure reason. Review traceability from CORE.md requirements to tests and decisions before implementation planning.

## 12. Sources consulted for this protocol

The following were used for the preliminary methodology and candidate scan; the full research review has not been conducted. Accessed 2026-12-29. Link to original materials rather than redistributing them. Verify exact reuse terms at the selected commit/version before copying any code, dataset, weights or illustrations.

1. Kitchenham, B., and Charters, S. (2007). *Guidelines for Performing Systematic Literature Reviews in Software Engineering*, EBSE-2007-01, v2.3. [Technical report][1]. Copyright indicated in report; link only.
2. PRISMA 2020. [Statement and checklist][2]; [flow diagram](https://www.prisma-statement.org/prisma-2020-flow-diagram). Adapted reporting principles; flow diagram templates are CC BY 4.0.
3. [riashah1204, Retail Shelf Object Detector][3]. README inspected; code and weight permissions unverified.
4. [mzeshanqaisar, Smart Retail Inventory Monitoring][4]. README inspected; code and weight permissions unverified.
5. [AbhayJuloori, Shelf Gap Detection][5]. README inspected; code, model and dataset reuse terms require verification.
6. Goldman et al. (2019). *Precise Detection in Densely Packed Scenes*, CVPR. [Paper][6]. [Dataset project](https://github.com/eg4000/SKU110K_CVPR19). Link only; verify dataset license before use.
7. Ultralytics. [SKU-110K dataset documentation][7]. Dataset has a generic object class.
8. Ultralytics. [YOLO performance metrics][8]. Use version-pinned evaluation conventions.
9. Ultralytics. [Benchmark mode][9]. Use matched comparison conditions and actual target hardware.
10. Ultralytics. [Licensing guidance][10]. Vendor terms are a selection constraint; confirm applicable terms before retail deployment.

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

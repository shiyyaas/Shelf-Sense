# R22 — YOLO versus DETR: retail detector selection protocol

**Status:** executed — results in [22-yolo-vs-detr.md](22-yolo-vs-detr.md). Track A and Track C completed; Track B (matched fine-tuning) remains blocked on GPU access. This file is kept as the pre-registration so the criteria can be checked against the outcome.  
**Date:** 2026-12-29  
**Scope:** [CORE.md](../../CORE.md) and [PLAN.md](PLAN.md)  
**Related studies:** [R04](04-detector-selection.md), [R13](13-training-infrastructure.md), [R16](16-pretrained-retail-models.md), [R20](20-feasibility-results.md), [R21](21-final-recommendation.md)  
**Decision affected:** D05 and D18 (see [decisions.md](decisions.md)).

## 1. Question

Can ShelfSense use a retail-trained YOLO model instead of DETR, preferably without training? If adaptation is needed, which model family meets the project's actual SKU recognition, visible counting, speed, licensing and deployment requirements at the lowest practical cost?

The approved CORE explicitly names YOLO. Treat YOLO as the primary implementation path, not as the predetermined benchmark winner. DETR remains a comparison candidate. Changing CORE from YOLO to DETR requires owner approval.

## 2. Prior research and corrections

R16 established that a retail-trained DETR checkpoint runs and that generic COCO YOLOX weights are unsuitable for detecting the intended shelf products. It did **not** demonstrate that DETR is architecturally better than YOLO: the training domains, model capacities, native resolutions and operating points differed.

R16's cross-store set was partially annotated. A prediction-to-annotation ratio of 6.38 is not a measured overcount relative to the total number of visible products. Visual inspection suggests false positives, but unlabelled real products are not false positives without exhaustive ground truth. Amend the interpretation in the affected studies at execution time, preserving original results and provenance.

Neither DETR's single generic product class nor the generic YOLOX control establishes SKU identity. Product-localization and SKU-recognition decisions must be separate.

## 3. Preliminary discovery and screening

A focused GitHub/model-hub search found additional retail YOLO candidates worth screening. These are leads, not independently verified, approved downloads or deployable models.

| Candidate | Reason to investigate | Gate |
|---|---|---|
| [chistopat SKU-110K YOLO11](https://huggingface.co/chistopat/sku110k-yolo11-object-detector) | Model card lists nano and small retail-trained PyTorch and ONNX exports; reported test mAP50 0.906 / 0.927 | Verify exact checkpoint terms, training lineage, test split and reproducibility; research-only until rights resolved. |
| [LocalFirst Vision YOLOv8n](https://huggingface.co/jz67/localfirst-vision-yolo) | Model card lists shelf-facing checkpoint and training details | AGPL-3.0 stated; verify permitted evaluation and training data terms. |
| [Htet-ThuAung SKU110K YOLOv8](https://github.com/Htet-ThuAung/sku110k-yolov8-shelf-detector) | GitHub candidate for dense shelf detection | Inspect repository, artifacts, data and license before reuse. |
| [YOLOX](https://github.com/Megvii-BaseDetection/YOLOX) | Existing adapter and training workflow; permissive source-code license | Verify pretrained weight and dataset terms separately; search retail-trained variants. |
| [DETR-R50 SKU-110K](https://huggingface.co/is36e/detr-resnet-50-sku110k) | Existing benchmark and retail-trained reference | Verify upstream dataset restrictions and derived-weight rights despite model-card license. |
| [D-FINE XL SKU-110K](https://huggingface.co/benjamintli/dfine-xl_sku110k) | Secondary transformer comparator | Verify checkpoint, rights, benchmark and CPU feasibility. |

Search GitHub, Hugging Face, Roboflow Universe, paper repositories, Kaggle, official model repositories and references from relevant papers. Search terms: retail YOLO weights, grocery product SKU detection, SKU110K YOLOX ONNX, shelf YOLO11 checkpoint, retail YOLO edge CPU, SKU-level retail detection, planogram detection. Search actively for counterexamples to prior exclusions, including existing openly licensed checkpoints. Verify dates and versions and log search/screening counts per AGENTS.md. Stop when two targeted search rounds produce no material new candidates or the question is adequately answered. Do not repeat R16 unnecessarily.

For each candidate capture source URL, immutable revision, weight filename/format/size/checksum, model architecture, runtime dependencies, train data, class list, number of SKUs, evaluation split, claimed metrics, hardware, model/documentation license, training-data license, checkpoint license and maintenance. Reject undocumented or incompatible artifacts for production; distinguish unavailable/key-gated candidates from technically failed ones. No untrusted weight deserialization or remote code execution without review; prefer safetensors/ONNX where supported.

## 4. Experimental protocol

### 4.1 Rights and data readiness

- Hold commercial deployment rights separately from permission for internal academic experiments. A permissive model-card tag does not establish the rights of upstream weights or non-commercial training data. Record each link in the provenance chain. No commercial release of unclear artifacts.
- Examine AGPL-compatible open-source use and the vendor's commercial licensing option separately; do not assume a closed product is mandatory or a paid license is approved. Do not treat export to ONNX or an API wrapper as removing license obligations.
- For YOLOX, investigate unresolved official-checkpoint licensing questions ([example](https://github.com/Megvii-BaseDetection/YOLOX/issues/1915)) rather than inferring rights only from the source-code license.
- Use SKU-110K only for permitted research and generic facing localization. Check exact release, held-out split and training exclusion. Audit the Polish CC-BY-4.0 dataset for full versus sampled labels, SKU vocabulary, actual usable images, permissions and duplicates. Use partial annotations for labelled-target recall only; not precision, AP, count MAE or count ratio as true stock error.
- Create a small exhaustively hand-annotated, rights-cleared evaluation subset of representative shelf images for reliable cross-domain counts. Use real store imagery only with permission. Start with an exploratory subset, then expand before final selection (proposed 50–100 fully labelled images across multiple sessions/shops if available). Document availability and uncertainty, not fabricated sample sizes.
- Maintain separate public benchmark, fully labelled cross-domain, SKU-identity and planogram test sets. Group by session/store/shelf, remove near-duplicates, freeze held-out data and label policy. Avoid leakage during fine-tuning and checkpoint selection.

### 4.2 Three distinct comparisons

| Track | Purpose | Candidates and controls |
|---|---|---|
| A — existing checkpoint | Which downloadable model works best immediately? | At least one permitted retail-trained YOLO checkpoint and retail-trained DETR; YOLOX-COCO and empty detector retained as controls. Add other strong candidates only where justified. |
| B — equal adaptation | Which architecture learns better from the same data? | YOLOX small/medium and DETR or a comparable transformer; add other license-compatible YOLO variants after screening. Use same lawful dataset, train/val/test split, matched compute budget, image-size regimes and seed set; separately report generic versus retail initialization. |
| C — deployment | Which viable model is best for the system? | Shortlisted models exported to supported deployment formats, benchmarked on equivalent CPU hardware and the same complete observation pipeline. |

Track A can compare real product options, but not architecture superiority. For Track B control pretraining provenance as far as possible: compare equivalent generic initialization, and in a separate experiment compare matched allowed retail-adapted checkpoints when available. If matched checkpoints are unavailable, report the confound and narrow the conclusion. Use matched latency/parameter tiers where feasible as well as budget-matched training. Train only a cheap pilot first, then scale shortlisted runs; run three seeds where resources permit and report departures. Give each model a comparable validation tuning budget for input resolution, confidence, maximum detections, NMS (where applicable), query limits and tiling; no tuning on test. Compare both common 640-pixel (where supported) and native/recommended configurations and disclose all effective input sizes.

### 4.3 Required evaluations

- **Generic detection:** class-agnostic mAP50, mAP50–95, precision, recall, AP by object size/density, duplicate and missed detection rates; common one-to-one evaluator, matched IoU and confidence reporting. Inspect prediction cap saturation in dense shelves.
- **SKU identification:** compare direct multi-class YOLO versus generic detector plus product-crop classifier/catalog matching, against the same defined SKU set. Use SKU macro-F1, per-class AP/recall, confusion pairs, unknown false acceptance and rejection coverage. Generic single-class models cannot pass the identity gate. Test visually similar packaging, label changes, views and unseen products.
- **Counting:** per-image/per-SKU MAE, RMSE, signed bias, WAPE on fully labelled valid observations, exact count rate, duplicate counts and zero-count handling; show assessable coverage and refusal rate as separate metrics. Do not confuse a visible product/facing with physical inventory.
- **Shelf state:** independent ground-truth occupancy and expected SKU per slot; evaluate gap and misplaced precision, recall and F1 separately, including obstruction, cropping and unassessable views. Reuse the existing state contract. No planograms means slot evaluation stays blocked.
- **Robustness:** slices for dense shelves, tiny packages, blur, angle, glare, occlusion, dark packaging, similar products and a different store. Report subgroup denominators, paired errors and bootstrap uncertainty by image or session where appropriate.
- **Performance:** same CPU runner, thread count, batch size 1, resolution policy and decoded images, fixed warm-ups and at least 30 timed repetitions; report p50/p95 end-to-end and model-only latency, peak RSS, model size, throughput and export parity. Repeat shared-runner tests to quantify variance. Compare ONNX Runtime and OpenVINO only for supported verified exports. Integrate identical counting and slot logic for downstream tests.
- **Video:** reuse frame sampling and track merge prototype only after still-image validation; compare against hand-counted or tracked products in the clip. Never sum frame counts; rendered video is integration evidence, not real video validation.

### 4.4 Remote execution

Reuse existing dataset loaders, evaluation harness, adapters, GitHub Actions and experiment registers; add adapters and a parameterized common remote workflow rather than contradictory scripts. Standard CI handles CPU checkpoint evaluation and integration tests. GPU fine-tuning uses the documented Kaggle path only with authorized credentials and dataset transfer; report missing compute or permission as a blocker. Never pay or commit secrets, restricted checkpoints, private footage or personal data. Do not compile on the owner's laptop. Preserve hashes, configs, dataset split manifests, seed, logs, artifact links, annotated failure examples (where allowed) and exact source commit. No release.

## 5. Results

**Planned only.** The new candidates in Section 3 were discovered through repository/model-card search, not downloaded or independently tested in this planning step. The existing DETR and generic YOLOX results remain prior research. No numerical result from this protocol exists yet.

Execution milestones:

1. Verify candidate downloads and rights; create model registry with research-only/deployable/blocked classifications.
2. Audit data completeness; freeze the common benchmark and evaluation protocol before test inference.
3. Run Track A; document side-by-side accuracy, counts, CPU cost and failures.
4. If no ready model suffices, run Track B using approved lawful data and GPU resources; if blocked, record the precise dependency rather than inventing results.
5. Validate SKU recognition and shelf-state integration; run Track C and video experiments where inputs permit.
6. Produce a decision report with evidence, risk, effort, deployment rights and a ranked shortlist showing why each candidate was selected or rejected.

## 6. Limitations

No fully annotated target-store data, approved remote GPU credentials or complete checkpoint permission chain have been established by this planning step. Prior public samples are small and one cross-domain sample has incomplete labels. Public generic facing datasets do not validate SKU-level identity or planograms. Any blocked comparison or uncertain licensing must be clearly stated, not interpreted as a result against the model.

## 7. Decision

Keep YOLO as the primary approved project approach until the owner sees the new evidence. Do not replace CORE or lock production to DETR. Pre-register final acceptance criteria with the owner/store before examining held-out data, adopting the existing plan's proposed targets only as provisional. Rank candidates by:

1. Verified permissible intended usage (hard gate).
2. SKU identity, visible counting and shelf-state validity (hard task gates; not established by mAP alone).
3. Cross-domain accuracy and failure coverage.
4. CPU latency, memory and operational cost.
5. Reuse vs required annotation/fine-tuning effort.

If a ready-to-use YOLO meets the agreed requirements, prefer reuse. If it does not, compare fine-tuning rather than training from scratch. If DETR materially outperforms equally evaluated YOLO under the real constraints, present the evidence and request explicit owner approval for a CORE change. If data or rights prevent a conclusion, retain both candidates as provisional; do not claim a winner.

## 8. Deliverables and open inputs

Update this study with verified results and limitations; preserve prior versions in Git. Update the research index, evidence/search/experiment registers, D05/D18 decisions and risks; add a comparison matrix and reproducible benchmark artifacts. Cross-reference R04/R16/R20/R21 and correct interpretation of partially labelled data without rewriting measured predictions.

Owner inputs only when needed: permission for store imagery and labels; approved remote GPU access if fine-tuning; intended licensing/distribution model; target device and acceptable task-specific accuracy/latency. Continue independent CPU/public-data work while blocked.

## 9. Sources

Preliminary leads accessed 2026-12-29; links only, not redistribution. Check terms at the selected revision during execution.

- [SKU-110K YOLO11 model card](https://huggingface.co/chistopat/sku110k-yolo11-object-detector) — repository-reported weights and metrics; rights not independently established.
- [LocalFirst Vision YOLO model card](https://huggingface.co/jz67/localfirst-vision-yolo) — AGPL-3.0 stated for weights; upstream rights require verification.
- [SKU110K YOLOv8 shelf detector repository](https://github.com/Htet-ThuAung/sku110k-yolov8-shelf-detector) — preliminary lead.
- [YOLOX official repository](https://github.com/Megvii-BaseDetection/YOLOX) — Apache-2.0 source; [checkpoint licensing question](https://github.com/Megvii-BaseDetection/YOLOX/issues/1915) remains a clarification lead.
- [SKU-110K dataset documentation](https://docs.ultralytics.com/datasets/detect/sku-110k) — single generic object class.
- [Ultralytics benchmark guidance](https://docs.ultralytics.com/modes/benchmark) — match hardware and settings.
- Existing R16 and R20 studies for prior DETR results and limitations.

## 10. Reproducibility

Future benchmark rows must include source commit, model/weight hash, dataset/split hash, config, evaluator version, runtime, hardware, seed, measured metrics and artifact links. The existing research-document validator and GitHub Actions must pass. No benchmark was executed for this planning document.

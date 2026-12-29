# Research decisions register

Every decision records who owns it and when it is needed. A decision without an owner is an open question; open questions live at the bottom of this file and must be resolved before the gate that depends on them.

Status values: `accepted`, `rejected`, `superseded`, `open`, `blocked`.

## Decisions

### D01 — Research protocol revision 2 replaces revision 1
- **Status:** accepted
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [PLAN.md](PLAN.md) revision history; defects 1–10 listed there.
- **Alternatives rejected:** keep revision 1 and note the gaps informally.
- **Why:** revision 1 could not start without a store and left licensing, sample size and gap targets undefined.

### D02 — Separate Track A (public data) from Track B (field study)
- **Status:** accepted
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [PLAN.md](PLAN.md) §1.1.
- **Why:** every work package downstream of R02 was blocked, so no research could begin at all. Track A now runs alone and never substitutes for Track B evidence.

### D03 — GPU training must run on an approved remote runner
- **Status:** blocked (partially resolved: D08 selects the backend; only credentials are missing)
- **Owner:** repository owner (must choose: paid GitHub GPU larger runner, self-hosted runner, or an external training service)
- **Needed by:** before R04 experiments (G3)
- **Evidence:** GitHub-hosted standard runners have no GPU; GPU-powered larger runners require a paid Team or Enterprise plan, which this repository does not have ([GitHub docs](https://docs.github.com/en/actions/using-github-hosted-runners/using-larger-runners/about-larger-runners)). [AGENTS.md](../../AGENTS.md) forbids building on the owner's machine.
- **Consequence while blocked:** no training experiment may be reported. A CPU-only inference benchmark on pretrained public weights is still possible.

### D04 — SKU-110K is a research-only dataset for ShelfSense
- **Status:** accepted
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [03-datasets.md](03-datasets.md); dataset README restricts use to academic, non-commercial purposes.
- **Consequence:** SKU-110K may train and evaluate a labelled prototype, and may not be part of any model shipped to or trained for a retailer. Any prototype trained on it is marked non-commercial in every report.

### D05 — Default detector family is Apache-2.0
- **Status:** accepted (default, reversible)
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [04-detector-selection.md](04-detector-selection.md); Ultralytics is AGPL-3.0, YOLOv9/v7/v6 are GPL-3.0, YOLOX/RT-DETR/RF-DETR/MMDetection/NanoDet are Apache-2.0.
- **Alternatives rejected:** build on Ultralytics YOLOv8/YOLO11, which the three reference repositories use, unless the owner buys a commercial licence or accepts AGPL source disclosure for the dashboard.
- **Revisit trigger:** owner states an intent to publish the dashboard source under AGPL, or buys a licence.

### D06 — Gap and misplacement truth must come from slots, not from box-derived gaps
- **Status:** accepted
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [06-shelf-arrangement.md](06-shelf-arrangement.md); a published row-gap method reproduces a box-derived reference at F1 0.597 yet reaches only 27% hand-audited precision.
- **Consequence:** slot truth is planogram or human slot annotation. Box-derived gaps may be a feature, never the reference.

### D07 — Do not reuse code from the three scanned repositories
- **Status:** accepted
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [01-existing-solutions.md](01-existing-solutions.md); two have no licence file, the third is MIT code on non-commercial data. Ideas and interface patterns may be adopted; code may not be copied without written permission.

### D08 — Kaggle is the training backend; Colab is excluded on terms
- **Status:** accepted
- **Owner:** repository owner (must supply Kaggle credentials)
- **Date:** 2026-12-29
- **Evidence:** [13-training-infrastructure.md](13-training-infrastructure.md); E19–E22.
- **Alternatives rejected:** Google Colab free tier (terms disallow driving runtimes outside the notebook UI, and no quota is published), Lightning AI (free tier has no GPU), GitHub-hosted runners (CPU only; GPU larger runners are paid).
- **Why:** Kaggle is the only free tier with a stated quota (30 h/week), a documented 12 h session cap, and terms that permit programmatic execution. Resume support makes the cap survivable.
- **Consequence while credentials are missing:** no fine-tuning run may be reported; `experiments.csv` keeps the blocked row.

### D09 — CPU inference is sufficient for serving; GPU is needed only for training
- **Status:** accepted
- **Owner:** R08 owner
- **Date:** 2026-12-29
- **Evidence:** [14-benchmarks.md](14-benchmarks.md) §5.1 and §5.5 — 85.0 ms p50 / 94.4 ms p95 at 640 px on one run, 178.8 ms p50 on a second run of the same commit, 357 MiB peak RSS on 4 vCPU. The order of magnitude is what the decision rests on.
- **Why:** the provisional p95 ≤ 5 s per image budget has roughly 50× headroom, so a store PC can serve without a GPU.
- **Scope:** single-image analysis. Video throughput and concurrent users are untested and remain open (Q06).

### D10 — A refused frame is reported as coverage, never scored as a zero count
- **Status:** accepted
- **Owner:** R05 owner
- **Date:** 2026-12-29
- **Evidence:** [14-benchmarks.md](14-benchmarks.md) §5.4; `benchmarks/run_cpu_benchmark.py::evaluate_pipeline`.
- **Why:** scoring a refusal as zero conflates "could not see" with "saw nothing", and lets a system improve its score by refusing everything. Coverage and false-refusal counts carry that information instead.
- **Consequence:** every counting or slot metric must be published with its coverage.

### D11 — The prototype is a research harness, not a product skeleton
- **Status:** accepted
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [15-prototype.md](15-prototype.md) §5.4, PLAN §11.
- **Why:** it exists to execute and falsify the R05/R06 contracts. Building the API, database and dashboard now would lock in decisions that R07 and R11 have not tested.
- **Consequence:** video clip semantics are specified but unimplemented; no dashboard claim may be made.

### D12 — Capture contract: uploads now, cameras later
- **Status:** accepted
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [17-camera-video-capture.md](17-camera-video-capture.md) §5.1, §5.6; CORE.md future scope.
- **Why:** one library (OpenCV) covers uploads, devices and RTSP, so the capture boundary can be designed once. Live monitoring is future scope, so enabling it now would expand the product without approval.
- **Consequence:** the product accepts images and video files, with an optional browser webcam for demonstrations. RTSP and ONVIF are designed for and disabled by default.

### D13 — Video is sampled frames plus merged tracks
- **Status:** accepted
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [17-camera-video-capture.md](17-camera-video-capture.md) §5.3; X05-VIDEO-DEDUP.
- **Why:** summing per-frame counts inflated the truth by 1.6× to 10.7× in measurement; merging into tracks brought it within 10% at the right sampling rate.
- **Consequence:** a product is counted once per track and a track must be seen at least twice. The sampling interval is a tuned parameter, recorded per run, never a constant.

### D14 — Build the application, reuse the components
- **Status:** accepted
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [18-existing-systems.md](18-existing-systems.md) §5.1–§5.4.
- **Why:** every complete shelf-monitoring system is closed or AGPL, while the components around them are permissive. The remaining application layer is small and specific.
- **Consequence:** no existing system is adopted. Label Studio, FiftyOne, Supervision, OpenCV, FastAPI and ONNX Runtime are the reuse surface; the catalogue, planogram, stock split, history, alerts and dashboard are ShelfSense's own work.

### D15 — FastAPI, SQLite in WAL mode, server-rendered frontend
- **Status:** accepted (revisitable)
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [19-stack-and-deployment.md](19-stack-and-deployment.md) §5.1–§5.2, §5.5.
- **Why:** typed validation and generated OpenAPI for a small API; SQLite gives concurrent readers with one writer and a single file to back up; a server-rendered UI keeps one deployable unit.
- **Consequence:** the pipeline stays framework-independent. PostgreSQL and a JavaScript framework are deferred to the point where multi-store or a richer UI is actually required.

### D16 — ONNX Runtime by default, OpenVINO optional on x86
- **Status:** accepted
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [19-stack-and-deployment.md](19-stack-and-deployment.md) §5.3; X07-RUNTIMES.
- **Why:** the same graph ran 1.87× faster under OpenVINO (73.3 ms versus 136.8 ms p50), which is worth having but not worth making the only path.
- **Consequence:** one runtime ships by default; the accelerator is a configuration flag. No GPU is required for inference.

### D17 — Host locally or on one small VPS, with no managed services
- **Status:** accepted
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [19-stack-and-deployment.md](19-stack-and-deployment.md) §5.7.
- **Why:** the single-store product needs one process, one database file and object storage; store footage is sensitive, so an on-premises option must remain possible.
- **Consequence:** moving between laptop, VPS and store server is a copy and a restart.

### D18 — Fine-tune a retail-trained Apache-2.0 detector; do not ship a foreign model
- **Status:** accepted; the model choice is superseded by D19, the fine-tuning decision stands
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [16-pretrained-retail-models.md](16-pretrained-retail-models.md) §5.2–§5.4; [20-feasibility-results.md](20-feasibility-results.md) §5.1–§5.2; X04, X06.
- **Why:** the only licence-clean retail-trained detector scores mAP50 0.880 in-domain but returns 6.4× too many boxes on another retailer's shelves; zero-shot recall was 0.00–0.03; COCO weights detect nothing. So the weights are not transferable and no-training is not an option, while in-domain accuracy shows training from scratch is unnecessary.
- **Consequence:** the baseline model is `is36e/detr-resnet-50-sku110k`, with `benjamintli/dfine-xl_sku110k` as the second candidate. Fine-tuning data comes from the owner's shelves or, failing that, the CC-BY-4.0 SKUs-on-shelves pack. No accuracy claim may be made for a retailer until the fine-tuned model is measured.

### D19 — YOLO11 is the primary detector family; DETR is not adopted
- **Status:** accepted
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [22-yolo-vs-detr.md](22-yolo-vs-detr.md) §5.2–§5.6, §5.8; X09, X10, X11.
- **Why:** with training data held constant (all five checkpoints are SKU-110K fine-tunes, one evaluator, thresholds chosen on validation and reported on a disjoint test shard), YOLO11s beats DETR-R50 on F1 (0.904 vs 0.788), mAP50-95 (0.569 vs 0.481), precision (0.909 vs 0.695), counting MAE (7.4 vs 48.3 products per image) and duplicate rate (0.000 vs 0.100), at 7.5× lower latency (182 vs 1362 ms) and 6.5× less memory (111 vs 717 MB). DETR leads only on tiny-product recall (0.333 vs 0.292). On a different retailer YOLO11 also transfers better (recall 0.923 vs 0.836) and its own boxes never overlap each other, which is the evidence that the earlier 6.4× ratio was annotation gaps and not over-counting.
- **Consequence:** YOLO11s is the accuracy reference and YOLO11n the camera-rate reference. This replaces the DETR baseline named in D18. CORE.md is unchanged. DETR remains a documented comparator only.

### D20 — No retail-trained checkpoint may ship; fine-tuning on CC-BY-4.0 data is the only clean path
- **Status:** accepted
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [22-yolo-vs-detr.md](22-yolo-vs-detr.md) §3.1, §5.7; E58–E62.
- **Why:** every downloadable retail-trained checkpoint is fine-tuned on SKU-110K, which is licensed for research only. A permissive tag on the weights cannot grant rights over the data-derived weights. The AGPL-licensed candidates additionally bind any distributed product to AGPL. So accuracy is no longer the binding constraint on shipping; licensing is.
- **Consequence:** shipping requires fine-tuning YOLO11 on the CC-BY-4.0 pack or on owner data. Until then every detector result is a research result and must be labelled as such. No retail-trained checkpoint may be described as production-ready.

### D21 — Visible counting may be promised; SKU identity may not
- **Status:** accepted
- **Owner:** repository owner
- **Date:** 2026-12-29
- **Evidence:** [22-yolo-vs-detr.md](22-yolo-vs-detr.md) §5.7; E58, E62.
- **Why:** all five available checkpoints are single-class, so none can name a product, and no public image-based multi-class SKU classifier exists. The best public labels for training one are 34.5% non-identities (`unknown_product`, `unreadable`) with inconsistent granularity between brand and SKU.
- **Consequence:** the dashboard may show counts, density and shelf-state flags. It must not show per-SKU recognition, facings-per-SKU or planogram compliance until a classifier trained on the owner's catalogue is measured.

## Open questions

| ID | Question | Owner | Needed by |
|---|---|---|---|
| Q01 | Which store or stores will provide permission, shelves, SKUs and staff time for Track B? | repository owner | G2 |
| Q02 | What is the target device for upload and review: store PC, tablet or phone, and what resolution? | repository owner | G3 |
| Q03 | What is the acceptable false-alarm rate for low-stock alerts, in events per bay per day? | repository owner and store | G2 |
| Q04 | How many annotation hours per week are available, and is a second annotator available for the agreement subset? | repository owner | G2 |
| Q05 | Is the dashboard going to be distributed to a retailer (triggering AGPL obligations) or kept internal? | repository owner | G4 |
| Q06 | Is a CPU-only deployment acceptable if p95 latency exceeds 5 s, or is GPU hardware assumed? | repository owner | G4 |
| Q07 | Should the first fine-tune use store imagery, or the CC-BY-4.0 SKUs-on-shelves pack as a stand-in? | repository owner | G4 |
| Q08 | Is the name "ShelfSense" free to use, given an existing model family of the same name? | repository owner | G4 |

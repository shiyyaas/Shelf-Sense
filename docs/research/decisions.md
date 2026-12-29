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

## Open questions

| ID | Question | Owner | Needed by |
|---|---|---|---|
| Q01 | Which store or stores will provide permission, shelves, SKUs and staff time for Track B? | repository owner | G2 |
| Q02 | What is the target device for upload and review: store PC, tablet or phone, and what resolution? | repository owner | G3 |
| Q03 | What is the acceptable false-alarm rate for low-stock alerts, in events per bay per day? | repository owner and store | G2 |
| Q04 | How many annotation hours per week are available, and is a second annotator available for the agreement subset? | repository owner | G2 |
| Q05 | Is the dashboard going to be distributed to a retailer (triggering AGPL obligations) or kept internal? | repository owner | G4 |
| Q06 | Is a CPU-only deployment acceptable if p95 latency exceeds 5 s, or is GPU hardware assumed? | repository owner | G4 |

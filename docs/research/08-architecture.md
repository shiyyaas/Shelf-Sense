# R08 — System architecture

**Status:** partial — ADR-001 accepted for the pilot; storage and dashboard deferred
**Date:** 2026-12-29
**Work package:** R08
**Track:** A for framing, B for confirmation
**Depends on:** R01 (complete), R04 (licence position only)
**Related:** [PLAN.md](PLAN.md) §8, [05-counting.md](05-counting.md), risks K09 and K11

## 1. Question

Which stack, ingestion path, storage scheme and notification mechanism best fit the approved workflow on the deployment device the store actually has?

## 2. Prior work and repository context

Revision 1 of the plan put an R08 start in sprint 2, before R04 supplied any evidence, which would have meant choosing a stack and then fitting evidence to it. Revision 2 moves the decision after R04. What can be settled now is the shape of the contract the stack must satisfy, because that comes from the counting and slot protocols rather than from the model.

## 3. Search method

Evidence reused from R01 rather than a new sweep: the reference implementations were read for stack choices, and their choices are recorded below as observed, not endorsed.

## 4. Evidence and quality

| ID | Source | Stack observed | Label |
|---|---|---|---|
| E02 | Smart Retail Inventory Monitoring | React + FastAPI + OpenCV + SQLite, with a Supabase schema file | repository-reported |
| E03 | Shelf Gap Detection | FastAPI service, `POST /predict`, JSON response | repository-reported |
| E04 | Databricks OSA | notebooks orchestrated as platform jobs | repository-reported |

## 5. Results

Constraints the architecture must satisfy, derived from the studies rather than from taste:

1. **Observation-centric storage.** The unit is an observation (image or clip, bay, timestamp, model version, layout version) carrying per-SKU counts and per-slot states. A bare per-SKU integer column cannot express `stale`, `not_assessable` or provenance, so it fails [05-counting.md](05-counting.md) §5.1.
2. **Layout versioning.** Planograms are versioned rows with `valid_from`, so slot results can be re-interpreted historically (see [schemas/planogram.schema.json](schemas/planogram.schema.json)).
3. **Refusal as a valid response.** The API must be able to answer "not assessable" with a reason, not just with data. This is what prevents a blocked view from becoming a zero count.
4. **Model and licence provenance per observation.** Because detector licences differ (D05), the stored observation records which model produced it, so a licence-incompatible model can be identified and removed later.
5. **No retailer data in public artifacts.** Uploads stay in restricted storage; logs carry ids, not images.

### 5.1 ADR-001 — inference runtime and observation contract (accepted)

**Context.** R14 measured a licence-clean detector on CPU and R15 produced a working pipeline. That is the first evidence this study has had.

**Decision.**

| Component | Choice | Why |
|---|---|---|
| Inference runtime | ONNX Runtime, CPU | 85 ms p50 at 640 px on 4 vCPU with no GPU; Apache/MIT-licensed runtime; the same artefact runs in CI and on a store PC |
| Model artefact | pinned `.onnx` with a recorded SHA-256 | the licence and the exact weights travel with the observation |
| Observation unit | JSON document (`shelfsense.observation.v1`) | carries model licence, planogram version, frame metrics, three counting states and six slot states |
| Analysis layer | pure Python + numpy, no framework | keeps counting and slot logic testable without a model, which is what let R14 separate pipeline behaviour from detection quality |
| Transport | none yet | PLAN §11 forbids building the API before R07 and R11 have tested the contracts |

**Alternatives rejected.** PyTorch at serving time (heavier, and the GPU is only needed for training); a bare per-SKU count table (cannot express `stale` or provenance, D10); a job queue (nothing to queue: one image takes 85 ms).

**Consequences.** The pilot needs no GPU. If throughput later demands batching, ONNX Runtime supports it without changing the contract. Storage and dashboard remain undecided, deliberately: both depend on R09's workflow test and on Q02.

Framing left open, to be settled after R04: FastAPI vs another Python service; SQLite vs PostgreSQL; single-process inference vs a job queue; local deployment vs hosted. E02's SQLite choice suits a single store and fails multi-store, which is out of scope but worth knowing before choosing.

## 6. Limitations

No architecture decision has been made, so no implementation can be justified yet. The constraints above are inferred from protocol design, not measured against a running system under store load.

## 7. Decision

No ADR accepted. Deliberately deferred to after R04, per the revision 2 sprint order.

## 8. Remaining questions

1. Which device reviews results, and does it need offline tolerance? (Q02)
2. Is the dashboard distributed to a retailer, which would matter for AGPL if Ultralytics were used? (Q05)
3. Should a single-store pilot use SQLite with an explicit migration path, or start on PostgreSQL to avoid a later rewrite? Owner: R08 owner, after R04.

## 9. Sources

- E02, E03, E04 rows in [evidence.csv](evidence.csv); stack details from the repository READMEs cited in [01-existing-solutions.md](01-existing-solutions.md).

## 10. Reproducibility

Framing only. ADRs will be recorded in [decisions.md](decisions.md) with the alternatives examined, and the pipeline contract tests will run in CI before G5.

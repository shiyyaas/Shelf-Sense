# ShelfSense research — index

Entry point for ShelfSense research. The protocol lives in [PLAN.md](PLAN.md); this page records what actually exists, what is blocked, and what the evidence currently supports.

## Read in this order

1. [CORE.md](../../CORE.md) — the approved product scope.
2. [PLAN.md](PLAN.md) — research protocol, revision 2, including the execution tracks and the licensing gates.
3. [12-synthesis.md](12-synthesis.md) — what the evidence establishes today, and what must not be claimed yet.

## Studies

| Study | State | One-line result |
|---|---|---|
| [00 — Toolchain and CI](00-toolchain.md) | complete | Research artifacts are machine-validated in CI; G0 closed. |
| [01 — Existing solutions](01-existing-solutions.md) | complete | 19 retail-shelf repositories screened; none carries a reusable licence; no public implementation detects misplacement. |
| [02 — Field requirements](02-field-requirements.md) | blocked | Capture and interview protocol ready; needs a store. |
| [03 — Datasets and annotation](03-datasets.md) | partial | SKU-110K and RPC are non-commercial; no public dataset has slot, gap or planogram labels. |
| [04 — Detector selection](04-detector-selection.md) | partial | Ultralytics is AGPL-3.0, so the default family is Apache-2.0; benchmark blocked on a GPU runner. |
| [05 — Counting](05-counting.md) | protocol | Visible-facing counting contract with measured/stale/not-assessable states and one-snapshot video semantics. |
| [06 — Shelf arrangement](06-shelf-arrangement.md) | protocol | Slot truth comes from planograms; the closest public gap method reaches 27% hand-audited precision. |
| [07 — Robustness](07-robustness.md) | blocked | Condition grid pre-registered; needs store imagery. |
| [08 — Architecture](08-architecture.md) | partial | Observation-centric constraints recorded; no ADR before R04 evidence. |
| [09 — Dashboard and operations](09-dashboard-operations.md) | blocked | Display vocabulary requirements fixed; workflow test needs a pipeline and staff. |
| [10 — Deployment](10-deployment.md) | partial | Licence matrix is the deployment gate; training blocked by the GPU decision. |
| [11 — Pilot validation](11-pilot-validation.md) | blocked | Pilot pre-registered; nothing measured. |
| [12 — Synthesis](12-synthesis.md) | partial | Track A synthesised; G2–G6 open. |

## Registers and records

- [decisions.md](decisions.md) — decisions D01–D07 with owners, plus open questions Q01–Q06.
- [risks.md](risks.md) — risk register K01–K12 with triggers and owners.
- [blocked-work-packages.md](blocked-work-packages.md) — the missing input for every blocked package.
- [evidence.csv](evidence.csv) — one row per source, with six quality scores and a verified licence status.
- [search-log.csv](search-log.csv) — every query, with counts and exclusion reasons.
- [experiments.csv](experiments.csv) — every run, including the blocked one.
- [schemas/](schemas/README.md) — column definitions plus the dataset and planogram manifest schemas.
- [studies/_TEMPLATE.md](studies/_TEMPLATE.md) — required shape of a study.

## Gate status

| Gate | State | Basis |
|---|---|---|
| G0 Toolchain ready | closed | `research-checks.yml` passing |
| G1 Research baseline | closed for Track A, blocked for Track B | R01 complete, R02 blocked |
| G2 Data ready | open | needs store permission, labels and planograms |
| G3 Technical viability | blocked | needs a GPU runner (D03) and store data |
| G4 Implementation decision | open | no ADR yet by design |
| G5 Pilot readiness | open | no integrated build |
| G6 Go/no-go | open | no pilot |

## What the evidence supports today

- Choosing an Apache-2.0 detector family and excluding Ultralytics and the GPL YOLO variants from a closed product (D05).
- Treating SKU-110K and RPC as non-commercial research data only (D04).
- Requiring planogram or human slot truth for empty-slot and misplacement scoring (D06).
- Reporting gap detection as a triage signal until slot F1 is measured, because the nearest public method reaches 27% hand-audited precision.
- Refusing code reuse from the scanned repositories (D07).

## What it does not support

- Any claim about ShelfSense accuracy, shelf availability or notification reliability in a real store.
- Any mAP, count error or slot F1 attributed to ShelfSense: every number in these studies belongs to another project and is labelled as such.
- Any statement about the retailer's SKUs, because no retailer has provided a SKU list yet.

## Reproducing the checks

```bash
python3 scripts/check_research_docs.py
```

CI runs the same script in `.github/workflows/research-checks.yml`. A local pass without a CI pass is not a pass (AGENTS.md).

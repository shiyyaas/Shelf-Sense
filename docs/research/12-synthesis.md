# R12 — Synthesis

**Status:** partial (Track A synthesised and now measured; Track B blocked)
**Date:** 2026-12-29
**Work package:** R12
**Track:** A and B
**Depends on:** R00, R01, R03, R04, and the blocked set in [blocked-work-packages.md](blocked-work-packages.md)
**Related:** all studies, [decisions.md](decisions.md), [risks.md](risks.md)

## 1. Question

What can be decided now on the evidence available, what must not be claimed, and what should be built first when the blockers clear?

## 2. Prior work and repository context

This synthesis covers Track A only. It exists so that the plan produces decisions rather than a pile of reading, and so that the blocked packages are visible as blockers instead of as omissions.

## 3. Search method

No new searching. Every claim below traces to a study and, through it, to an `evidence.csv` row.

## 4. Evidence and quality

| Study | Status | Decides |
|---|---|---|
| [00-toolchain.md](00-toolchain.md) | complete | research artifacts validated in CI; G0 closed |
| [01-existing-solutions.md](01-existing-solutions.md) | complete | no reusable code in the field; requirements adopted from E02's design |
| [02-field-requirements.md](02-field-requirements.md) | blocked | nothing yet; capture protocol ready |
| [03-datasets.md](03-datasets.md) | partial | SKU-110K research-only; store capture is a hard prerequisite |
| [04-detector-selection.md](04-detector-selection.md) | partial | Apache-2.0 default family; CPU latency and domain shift measured; fine-tuning blocked on credentials |
| [05-counting.md](05-counting.md) | partial | counting contract implemented and validated on synthetic scenes; video snapshot not implemented |
| [06-shelf-arrangement.md](06-shelf-arrangement.md) | partial | slot truth from planograms; six states implemented; no real-bay measurement |
| [07-robustness.md](07-robustness.md) | blocked | pre-registered condition grid |
| [08-architecture.md](08-architecture.md) | partial | ADR-001 accepted (ONNX CPU runtime, observation contract); storage deferred |
| [09-dashboard-operations.md](09-dashboard-operations.md) | blocked | vocabulary requirements |
| [10-deployment.md](10-deployment.md) | partial | licence matrix as deployment gate; training path settled; CPU serving measured |
| [11-pilot-validation.md](11-pilot-validation.md) | blocked | pre-registered pilot design |

## 5. Results

### 5.1 What the evidence establishes

1. **The open-source retail shelf field is a set of demos, not a product.** 19 screened repositories, none with a permissive licence, one measured evaluation, zero implementations of misplaced-product detection against a planogram.
2. **Gap detection from detected boxes is not a stock signal.** The best-documented public attempt reaches F1 0.597 against its own derived reference and 27% precision against a human audit. Slot truth has to come from planograms.
3. **The convenient stack is legally unusable for a closed product.** Ultralytics YOLO is AGPL-3.0 and SKU-110K and RPC are non-commercial, so the default path must be Apache-2.0 detectors on store-captured data.
4. **No public dataset contains slot, gap or planogram labels, and none holds named SKUs in shelf scenes.** Measurement of the two features that distinguish ShelfSense from a product counter is impossible without store data.

### 5.2 Traceability: CORE.md requirement → research → test → decision

| CORE.md requirement | Study | How it will be tested | Decision |
|---|---|---|---|
| Detect predefined products | R03, R04 | mAP@0.50:0.95, per-class precision/recall on a frozen split | D05 |
| Count visible quantities | R05 | per-SKU count error vs hand count, with degenerate baseline | counting contract |
| Identify empty shelf spaces | R06 | per-slot `empty` F1 against planogram truth | D06 |
| Recognise misplaced products | R06 | per-slot `misplaced` F1 against planogram truth | D06 |
| Product management | R08, R09 | vocabulary and provenance checks in workflow test | pending |
| Upload images and videos | R05, R08 | snapshot semantics metrics for clips | pending |
| View detection results | R09 | workflow test with corrections counted | pending |
| Monitor shelf conditions | R05, R06, R09 | state coverage: measured / stale / not assessable | pending |
| Low-stock notifications | R09, R10 | alert precision, duplicates, delivery failure | pending |
| Historical reports and analytics | R08, R09 | observation provenance survives a planogram change | pending |
| Inventory insights | R05, R10 | visible ≠ actual enforced in data model and UI | pending |

### 5.3 Implementation backlog when blockers clear

Ordered by dependency, not by appeal:

1. **Decide the GPU path** (D03) — nothing trainable happens before this.
2. **Obtain store access, planogram and annotation capacity** (Q01, Q04) — the other hard prerequisite.
3. **Build the measurement harness first**: manifest loader, planogram loader, evaluator, `experiments.csv` writer. A pipeline with no evaluator produces opinions.
4. **Run M1/M2 detector comparison** (R04) with the degenerate baseline.
5. **Implement the counting contract** (R05) including the three states.
6. **Implement slot states** (R06) starting with plain shelves; add the stale-planogram refusal before any misplacement claim.
7. **Then** the dashboard, because its vocabulary depends on 5 and 6, not the reverse.
8. **Pilot** (R11) only after G5.

### 5.4 What must not be claimed

- That ShelfSense detects out-of-stocks, misplaced products or stock levels in any store. No store has been measured.
- Any mAP, count error or slot F1 as a ShelfSense result. The only numbers in these studies belong to other people's repositories and are labelled as such.
- That the public-data prototype works on retail SKUs. SKU identity on shelves is untested and public data cannot test it (R03 §5.1).

### 5.5 What changed once code and measurement existed

Three assumptions did not survive contact with a running system:

1. **"A pretrained detector gives us a baseline."** It does not. COCO weights returned zero detections on shelf scenes (mAP50 0.0). The baseline that matters is the constant always-occupied policy at 0.636 slot accuracy, which is now printed next to every slot metric.
2. **"CPU inference will be the bottleneck."** It is not: 85 ms p50 at 640 px, 357 MiB. The slowest component measured is the classical colour baseline at 449 ms, which quietly kills the "cheap non-ML fallback" idea.
3. **"Refusing to assess is the safe option."** Only if refusal is scored separately. The first version of the harness scored a refusal as a zero count, which would have rewarded a system for refusing everything; that is now fixed by reporting coverage (D10).

What has *not* changed: nothing measured here says anything about real shelves. The measured claims are about latency, about transfer failure, and about whether the contracts behave as specified.

## 6. Limitations

- Track A produced design decisions, not measurements. The plan's value now rests on the quality of those contracts, which only measurement can confirm.
- R02 is the single point of failure for every remaining package; if store access never arrives, the honest deliverable is a non-commercial public-data prototype plus this blocker record.
- The academic literature sweep is incomplete: no systematic coverage of planogram compliance or shelf-counting papers, so the method in R06 may duplicate published work.

## 7. Decision

Track A synthesis accepted. Gate status: **G0 closed**; **G1 closed for Track A, blocked for Track B**; G2–G6 open. No production claim, no release and no acceptance threshold is final.

## 8. Remaining questions

Consolidated from the studies, with owners:

| Question | Owner | Needed by |
|---|---|---|
| Store, permission and staff time (Q01) | repository owner | G2 |
| Target device and resolution (Q02) | repository owner | G3 |
| Tolerable false-alert rate (Q03) | store | G2 |
| Annotation capacity and second annotator (Q04) | repository owner | G2 |
| Dashboard distributed or internal, i.e. AGPL exposure (Q05) | repository owner | G4 |
| CPU-only acceptable (Q06) | repository owner | G4 |
| Remote GPU path (D03) | repository owner | G3 |
| Planogram availability and format | store | G2 |
| Retention period for imagery | store | G2 |

## 9. Sources

All sources are the `evidence.csv` rows cited by the individual studies. Nothing in this synthesis introduces a new source.

## 10. Reproducibility

- Run `python3 scripts/check_research_docs.py` to confirm every study, evidence row and link in this document set is consistent.
- Gate status is recorded in [README.md](README.md) and in [decisions.md](decisions.md); the ledger there is authoritative over prose.

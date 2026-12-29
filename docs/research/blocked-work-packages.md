# Blocked work packages

Track A ran without a store. Every package that needed store access, store data or an approved GPU runner is recorded here with the exact missing input and who must supply it. A blocked package is not an omission and not a pass (PLAN §10): no claim that depends on it may be made.

## Summary

| Package | State | Missing input | Owner | Unblocks gate |
|---|---|---|---|---|
| R02 field requirements | blocked | store contact, written permission, staff time | repository owner | G1 (Track B), G2 |
| R04 measured benchmark | blocked | approved remote GPU runner | repository owner (D03) | G3 |
| R05 measured count error | blocked | store imagery with hand counts | store + annotator | G3 |
| R06 slot benchmark | blocked | planograms or human slot annotation for real bays | store | G2, G3 |
| R07 robustness grid | blocked | store imagery across the condition grid | store | G3 |
| R09 workflow test | blocked | working pipeline plus a real bay and staff | repository owner | G4 |
| R10 cost and latency | blocked | target device, store environment, GPU decision | repository owner | G4 |
| R11 pilot | blocked | everything above | repository owner | G6 |

## R02 — Field requirements

Needs: a store that agrees in writing to have shelves photographed, staff observed and a manual baseline timed.

Already ready: the capture and interview protocol in [02-field-requirements.md](02-field-requirements.md) §5, including the manual-baseline method, geometry checklist, catalogue requirements, tolerances and workflow questions.

Why it blocks so much: every acceptance threshold in PLAN §7 is a proposal. Without R02 the count target, the false-alert tolerance and the workflow goal are guesses dressed as requirements.

## R04 — Measured benchmark

Needs: one of (a) a paid GitHub GPU larger runner, (b) a self-hosted runner with a GPU, (c) an owner-approved external training service. Standard GitHub-hosted runners are CPU-only, and AGENTS.md forbids building on the owner's laptop.

Already ready: the pre-registered run list B0–R1 in [04-detector-selection.md](04-detector-selection.md) §5.3, with fixed split, evaluator and sweep policy, and a `blocked` row in `experiments.csv` so the state is visible.

Possible in the meantime: a CPU inference benchmark on COCO-pretrained Apache-2.0 weights. It answers a latency question, not an accuracy question, and must be labelled that way.

## R05 — Measured count error

Needs: store images with hand-counted visible facings per SKU, produced under the counting unit defined in PLAN §5.1.

Already ready: the counting contract, the video snapshot semantics and the failure-mode list in [05-counting.md](05-counting.md).

## R06 — Slot benchmark

Needs: planograms per bay, or human slot annotation with slot polygons, plus the `valid_from` dates that make the stale-planogram refusal testable.

Already ready: the planogram schema, the six slot states, the assessability rules and the staged targets.

Note: this is the highest-risk package in the plan. It is the only capability with zero public implementations and the one with a measured 27% precision in the closest public attempt.

## R07 — Robustness grid

Needs: imagery at each level of the pre-registered condition grid. Synthetic fills may be used for a first pass only, reported separately.

## R09 — Dashboard workflow

Needs: a pipeline good enough to review, a real bay, and staff who are not the developers.

## R10 — Cost and latency

Needs: the target device, the store's connection and a retention policy. Cost rows are deliberately empty rather than estimated; an invented number in a cost table is worse than a blank one.

## R11 — Pilot

Needs: G2–G5 cleared. The pilot protocol is pre-registered in [11-pilot-validation.md](11-pilot-validation.md) so results cannot be retro-fitted.

## What would change this list

- A store committing access closes R02 and opens R05, R06, R07 and R09.
- An owner decision on the GPU path closes D03 and opens R04 experiments.
- A planogram export from the store closes the R06 prerequisite but not the annotation work.

# R11 — Pilot validation

**Status:** blocked
**Date:** 2026-12-29
**Work package:** R11
**Track:** B
**Depends on:** R05–R10
**Blocking input:** everything in [blocked-work-packages.md](blocked-work-packages.md).

## 1. Question

Does the assembled system beat manual shelf inspection on the agreed criteria — time, error, missed out-of-stocks — in a real store, with staff who are not the developers?

## 2. Prior work and repository context

PLAN §10 fixes the shape of the pilot: manual baseline on the same shelves and the same truth definition, frozen model, thresholds and planogram, counterbalanced task order, fresh-session retest after any post-test change. This study is that protocol committed in advance so the pilot cannot be retro-fitted to whatever the results turn out to be.

## 3. Search method

Not started. A search for published retail field evaluations was already a seed query in PLAN §4.1 but produced no usable result in the R01 scan, which is itself notable: the field reports benchmarks, not deployments.

## 4. Evidence and quality

| ID | Source | Deployment evidence | Label |
|---|---|---|---|
| E04 | Databricks OSA | commercial accelerator, no public outcome data | repository-reported |
| E02 | Smart Retail Inventory Monitoring | demo, no evaluation | repository-reported |

No source reports a store-level before/after comparison. ShelfSense's pilot would be producing evidence that the public field does not have, which raises the bar on methodology rather than lowering it.

## 5. Results

Pre-registered pilot design, to be executed only when the gates clear:

- **Shelf set:** the R02 bays, with planograms (or the pilot is restricted to counting and triage, not misplacement).
- **Manual arm:** associate inspects normally, timed, with the outcome recorded against the same truth definition used by the system.
- **Assisted arm:** associate reviews the dashboard output for those bays, timed, with corrections recorded.
- **Order:** counterbalanced per bay to reduce learning effects.
- **Primary outcomes:** median time per bay, missed empty slots, false empty claims, corrections per bay, and alert outcomes (precision, duplicates, delivery).
- **Freeze:** model hash, thresholds and planogram version recorded before scoring. Any change afterwards triggers a fresh-session retest, not an edited report.
- **Separation:** public-benchmark numbers, store held-out numbers and pilot numbers are reported in separate tables. They are never averaged.

## 6. Limitations

- The pilot as designed has no statistical power discussion yet; the number of bays and sessions will decide whether a time difference is detectable, and that must be computed before the pilot rather than after.
- Staff who know the system was built by the person running the trial behave differently; no blinding plan exists yet.

## 7. Decision

No go/no-go decision exists. Gate G6 stays open until the pilot runs.

## 8. Remaining questions

1. How many bays and sessions give a detectable effect on median inspection time? Owner: R11 owner, before the pilot.
2. Who administers the trial so the assisted arm is not run by a developer? Owner: repository owner.

## 9. Sources

- E02, E04 rows in [evidence.csv](evidence.csv); PLAN §10 for the protocol.

## 10. Reproducibility

The pilot report will include the raw per-bay timings, correction counts and alert log summaries, with no store-identifiable data, so a later reader can recompute the medians instead of trusting the summary.

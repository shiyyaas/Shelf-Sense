# Blocked and partially blocked work packages

Track A ran without a store and without owner credentials. This page records, for every package that cannot fully close, the exact missing input and who must supply it. A blocked package is not an omission and not a pass (PLAN §10): no claim that depends on it may be made.

Status vocabulary: **blocked** (cannot start), **partial** (part done, measurable part missing), **complete**.

## Summary

| Package | State | What exists | Missing input | Owner | Gate |
|---|---|---|---|---|---|
| R02 field requirements | blocked | capture and interview protocol | store contact, written permission, staff time | repository owner | G1 (B), G2 |
| R04 detector selection | partial | licence matrix, CPU latency, domain-shift measurement, YOLOX decode | fine-tuned accuracy on shelf data | Kaggle credentials (D08) | G3 |
| R05 counting | partial | contract implemented and validated on synthetic scenes | store images with hand counts | store + annotator | G3 |
| R06 slot states | partial | six-state machine implemented, planogram truth, stale refusal | planograms or human slot labels for real bays | store | G2, G3 |
| R07 robustness | blocked | pre-registered condition grid | store imagery across conditions | store | G3 |
| R09 dashboard | blocked | display vocabulary requirements | working pipeline on real bays and staff time | repository owner | G4 |
| R10 deployment | partial | licence matrix, CPU viability measured, cost structure | target device, retention policy | repository owner | G4 |
| R11 pilot | blocked | pre-registered pilot design | everything above | repository owner | G6 |
| R16 pretrained models | complete (public data) | model matrix, independent in-domain and cross-store measurements, licence chain | nothing for the research; store fine-tuning needs store data or a decision to use the CC-BY-4.0 pack (Q07) | repository owner | G3 |
| R17 capture and video | partial | capture contract, sampling and merge measured on a rendered pan | a physical camera, an NVR or an RTSP source to test acquisition | repository owner | G4 |
| R18 existing systems | complete (public sources) | vendor and component comparison with verified licences | vendor trials and pricing (not needed for the decision) | repository owner | — |
| R19 stack | complete | stack, runtime and hosting decisions with a measured runtime comparison | load test at expected volume | repository owner | G4 |
| R20 feasibility | partial | model integration, video merge, runtimes and pipeline all measured on public data | store imagery to measure accuracy | store | G3 |

## R02 — Field requirements

Needs: a store that agrees in writing to have shelves photographed, staff observed and a manual baseline timed.

Ready: the capture and interview protocol in [02-field-requirements.md](02-field-requirements.md) §5.

Why it blocks so much: every acceptance threshold in PLAN §7 is still a proposal. Without R02 the count target, the false-alert tolerance and the workflow goal are guesses dressed as requirements.

## R04 — Detector selection (partial)

Done: licence matrix across ten frameworks plus three newer candidates (E24–E26); CPU latency and footprint; a domain-shift measurement showing COCO weights detect nothing on shelf scenes; a verified YOLOX decode.

Missing: any fine-tuned accuracy number. The workflow exists ([13-training-infrastructure.md](13-training-infrastructure.md)) and needs `KAGGLE_USERNAME`/`KAGGLE_KEY` plus a dataset upload. This is now a credential blocker, not a design blocker.

Consequence: no model can be recommended on accuracy, and the comparison in [04-detector-selection.md](04-detector-selection.md) §5.3 stays unrun.

## R05 — Counting (partial)

Done: the counting contract is implemented and exercised end to end; on synthetic scenes it reaches WAPE 0.047 with 0 false refusals ([14-benchmarks.md](14-benchmarks.md) §5.3).

Missing: measurement against hand-counted real shelves, which is the only number that says whether the contract survives real occlusion and merged facings.

## R06 — Slot states (partial)

Done: all six states implemented and tested; planogram schema in use; stale-planogram refusal verified.

Missing: real planograms or human slot labels. Until a bay has slot truth, no `empty` or `misplaced` claim can be scored.

Note: still the highest-risk package. The closest public attempt reached 27% hand-audited precision, and our synthetic result says nothing about real shelves.

## R07 — Robustness grid

Needs: imagery at each level of the pre-registered grid. Synthetic fills may be used for a first pass only, reported separately.

Partly answered already: on synthetic scenes the gate refused 4/4 blurred and 1/1 blocked frames and no clean frame ([14-benchmarks.md](14-benchmarks.md) §5.4). Real-condition behaviour is untested.

## R09 — Dashboard workflow

Needs: a pipeline good enough to review, a real bay, and staff who are not the developers.

Constraint carried forward: the interface must show `measured` / `stale` / `not_assessable` and per-slot states, because the data model now produces them (D10).

## R10 — Deployment

Done: licence matrix as a hard gate; CPU serving viability measured (D09); cost structure defined with the training line at zero cash cost.

Missing: the target device, the store's connection and a retention policy. Cost rows stay empty rather than invented.

## R11 — Pilot

Needs: G2–G5 cleared. Protocol is pre-registered in [11-pilot-validation.md](11-pilot-validation.md) so results cannot be retro-fitted.

## What would change this list

- **Kaggle credentials** close R04's fine-tuning half and unlock the first real accuracy numbers.
- A store committing access closes R02 and opens R05, R06, R07 and R09.
- A planogram export closes R06's prerequisite but not the annotation work.

## R16–R21 — what the second research round could not close

- **R16 fine-tuning.** The research is complete: the model choice, the licence chain and the reason fine-tuning is needed are all evidenced (D18). What is missing is the fine-tune itself, and that needs either the owner's shelf imagery or an explicit decision to train on the CC-BY-4.0 SKUs-on-shelves pack (Q07). Until then, no accuracy figure may be attached to a retailer's shelves.
- **R17 hardware.** No camera, NVR or RTSP source was available. Acquisition is documented from standards (ONVIF, RTSP) and libraries (OpenCV, FFmpeg) and the sampling/merging logic is measured on a rendered pan, but nothing was tested against a real device.
- **R19 volume.** No load test was run. The single-writer SQLite claim rests on the documented WAL behaviour, not on a measurement at the expected upload rate.
- **R20 store accuracy.** Everything except accuracy on the owner's shelves was measured. That is the same Track B blocker as R05, R06 and R11.
- **Name check (Q08).** An existing model family is also called ShelfSense. Nothing about the research depends on it, but a public release does.

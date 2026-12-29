# R15 — Experimental detection pipeline

**Status:** working prototype; validated on synthetic data only
**Date:** 2026-12-29
**Work package:** R05, R06 implementation; feeds R07, R09
**Track:** A
**Depends on:** R05, R06, R14
**Related:** [14-benchmarks.md](14-benchmarks.md), [08-architecture.md](08-architecture.md), risks K09, K13, K14

## 1. Question

Can the approved features be assembled into one runnable pipeline whose parts stay independent, whose honesty rules hold under real wiring, and whose failures are visible rather than silent?

## 2. Prior work and repository context

R05 and R06 specified contracts; R14 measured a detector. Neither existed as code. CORE.md asks for upload of images and video, predefined product identification, visible counting, empty-space and misplacement detection, confidence handling and visual outputs — but PLAN §11 forbids building the production application before the research is settled. The prototype is therefore deliberately a research harness, not a product.

## 3. Search method

Component-level reuse was checked before writing anything: the detector decode follows the YOLOX reference export format rather than a guess, the metrics follow the COCO convention, and the split logic follows the leakage rule already agreed in R03. No third-party code was copied; the only reused artefacts are Apache-2.0 weights (E23) and the official trainer at a pinned commit (R13).

## 4. Evidence and quality

| Claim | Evidence |
|---|---|
| Detector adapter is correct | decode unit test against hand-computed geometry; `bus` 0.94 / `person` 0.88 on a real photo; COCO AP 1.0 on a synthetic perfect case |
| Counting contract holds | 6 unit tests: threshold, unknown exclusion, blocked frame, stale carry-over |
| Slot machine is complete | 6 unit tests covering all six states plus the stale-planogram refusal |
| Splits do not leak | 4 parametrised seeds, group assertion, near-duplicate refusal test |
| Metrics are right | hand-computed AP 51/101; perfect case 1.0; cross-class isolation |
| Pipeline runs end to end | 5 tests on rendered scenes, including a blocked frame |

54 tests pass locally and in CI (`tests` workflow, run 52508252409).

## 5. Results

### 5.1 Module boundaries

```
shelfsense/
  data/      manifests, planograms (schema-validated), splits, conversion, validation, synthetic scenes
  infer/     Detector interface + EmptyDetector, ColourBlobDetector, YoloxOnnxDetector
  analysis/  visibility gate, counting states, slot state machine
  evaluation/detection AP, count error, slot confusion, latency
  pipeline   one frame -> observation JSON (provenance, states, detections)
  visualize  overlay with boxes, slot polygons and assigned states
```

The boundaries are load-bearing rather than cosmetic: `analysis` never imports `infer`, so the slot logic cannot depend on a particular model; `evaluation` never imports the pipeline, so metrics cannot be tuned to it; every observation carries `model.licence` and `planogram.valid_from`, so a result can be withdrawn when either changes.

### 5.2 Behaviour that the prototype enforces

- A frame that fails the gate yields `not_assessable`, no counts, and the previous counts carried as a stale reference — never a zero (R05 §5.1).
- A slot with a dark occluder over it yields `obstructed`, never `empty` (R06 §5.2).
- A slot whose contents disagree with the planogram yields `misplaced` only above a confidence threshold, and `not_assessable` when the layout may be stale.
- Unknown products are counted separately and never silently folded into a known SKU.
- Every observation records the detector name, version, licence, weights origin, planogram id and frame metrics.

### 5.3 Failure cases observed

These come from the R14 run and from development, and each has a cause rather than a shrug:

| Symptom | Cause | Status |
|---|---|---|
| Undercount of 0.47 per image-SKU | adjacent facings of one SKU merge into one component when the separating edge is lost | expected; merged-box failure from R05 §5.3 |
| Zero detections on shelf scenes with COCO weights | domain shift: rendered packaging is not a COCO class | expected; motivates fine-tuning (R14 §5.2) |
| Blur radius 4 refused as unreadable | sharpness threshold 12 is conservative on 1,280×720 | provisional threshold, R14 question 1 |
| Colour baseline slower than the neural detector | iterative connected components in numpy | acceptable for a baseline, but it kills the "cheap fallback" idea |
| Obstruction detection needs dark, unsaturated pixels | a reflective or bright occluder is not detected | known gap; needs a trained occluder model in the pilot |

### 5.4 What is deliberately missing

- **Video**: the clip semantics in R05 §5.2 (one snapshot per bay, stability window, no temporal summing) are specified but not implemented. Uploading a video today would produce per-frame observations, not the contract's single snapshot.
- **Per-SKU fine-grained identity**: the prototype's classes are planogram SKUs, not packaging variants. Near-identical variants are exactly what R07 must test.
- **Multi-bay**: one image, one planogram. A panning clip across three bays is not handled.

## 6. Limitations

- Validated on rendered scenes only. Every accuracy figure in R14 is synthetic.
- The visibility gate's obstruction test is geometric and assumes dark occluders; a hand, a bright carton or a reflective door will not be caught reliably.
- Slot polygons are matched by detection centre point, so a facing straddling two slots is assigned to one and lost from the other.
- No performance work has been done beyond measuring: the colour baseline's 449 ms shows the analysis layer is not optimised, and it does not need to be yet.

## 7. Decision

- The prototype is accepted as the **research harness**: it implements the R05 and R06 contracts and is the thing R07 and R11 will measure.
- It is **not** a product skeleton. No API, no database, no dashboard, no queue.
- Video support is required before R09 can claim "upload video", so it stays on the next-milestone list rather than being quietly implied.

## 8. Remaining questions

1. Implement clip semantics before or after the first fine-tuned model? Owner: R05 owner. Recommendation: after, because a fine-tuned model changes the per-frame quality the snapshot rule must tolerate.
2. Should the obstruction test be replaced by a small trained occluder classifier, or by requiring the user to declare "view blocked"? Owner: R06 owner, after the pilot design.
3. Does the slot assignment need polygon overlap rather than centre point? Owner: R06 owner, when real bay geometry is available.

## 9. Sources

- Contracts: [05-counting.md](05-counting.md), [06-shelf-arrangement.md](06-shelf-arrangement.md).
- Measurements: [14-benchmarks.md](14-benchmarks.md).
- Weights and licence: E23.
- Code: `shelfsense/`, `tests/`, `benchmarks/`.

## 10. Reproducibility

```bash
python3 -m pytest -q                                  # 54 tests
python3 -m shelfsense.cli synth --out /tmp/scenes --count 4
python3 -m shelfsense.cli analyze --image /tmp/scenes/scene_001.jpg \
    --planogram /tmp/scenes/scene_001.planogram.json --detector colour \
    --out /tmp/observation.json --overlay /tmp/overlay.jpg
```

The overlay, the observation JSON and the synthetic scene are all produced from the seed, so a reviewer can regenerate and compare them exactly.

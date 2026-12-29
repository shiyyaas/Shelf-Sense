# R05 — Visible counting and video snapshots

**Status:** protocol design complete; measurement blocked
**Date:** 2026-12-29
**Work package:** R05
**Track:** A for the contract, B for measured error
**Depends on:** R03, R04
**Related:** [PLAN.md](PLAN.md) §6.2 and §7, [01-existing-solutions.md](01-existing-solutions.md), risks K09 and K10

## 1. Question

How should ShelfSense turn detections into a visible count that is honest about what a camera can see, and how should a video produce one number instead of a stream of conflicting ones?

## 2. Prior work and repository context

CORE.md promises product counts and inventory insights. AGENTS.md requires that visible on-shelf counts are never presented as store inventory. The only found implementation that takes this seriously is E02, which keeps `visible_stock` separate from billing-owned `actual_stock` and freezes the visible value while the view is blocked.

## 3. Search method

Reused the R01 scan rather than running a new sweep; the counting-specific queries from PLAN §4.1 (`retail product counting AND video`) were logged in `search-log.csv` and produced no candidate with a reported count error. That absence is itself the finding.

## 4. Evidence and quality

| ID | Source | Relevant finding | Label |
|---|---|---|---|
| E02 | Smart Retail Inventory Monitoring | separates visible from actual stock; freezes count behind a blocked view | repository-reported |
| E03 | Shelf Gap Detection | reports facing counts per image (e.g. 137 facings) but no count error | repository-reported |
| E05 | retail-shelf-monitor | reports OSA as a ratio rather than a count | repository-reported |

No source reports count error against a hand count, so the count-accuracy target in PLAN §7 has no public baseline to compare against.

## 5. Results

### 5.1 Counting contract

The unit is the **visible facing** (PLAN §5.1). The contract an implementation must satisfy:

1. A count is always attached to an observation: image or clip, bay, capture time, model version, layout version.
2. Each count carries a state: `measured`, `not_assessable`, or `stale`. There is no fourth state called "zero because we saw nothing".
3. `measured` requires the frame to pass the visibility gate: enough resolution per facing, no detected obstruction over the slot band, and a detector result that is not an empty frame from a failed decode.
4. A rejected frame never overwrites the last verified observation. The previous value ages into `stale` with its timestamp intact, mirroring E02's freeze behaviour.
5. Per-SKU counts sum to the per-shelf count only within the same observation and the same class map. Counts from different observations are never added together to build an inventory number.

### 5.2 Video semantics

A clip produces **one** snapshot, not a sum. The default rule for the protocol:

- Sample frames at a fixed stride, score each candidate on the visibility gate, and choose the frame whose accepted detections are most stable across its neighbours (highest agreement within a small temporal window).
- Store the chosen frame index, timestamp and per-SKU counts. Store the rejected-frame count too, so coverage is visible.
- Never aggregate across time into a total; a clip that pans across three bays must produce three observations keyed by bay, or one observation marked `not_assessable`.

The metrics that make this testable are defined in PLAN §6.2: count stability, timestamp error, frame coverage, duplicate suppression.

### 5.3 Counting failure modes to test explicitly

- **Merged boxes.** Two adjacent facings merged into one detection undercounts by half. This is the dominant dense-shelf error and the reason mAP@0.50 alone is not the deciding metric.
- **Split boxes.** One facing split into two detections overcounts and is worse than undercounting for a restock signal.
- **Occlusion by a hand, trolley or another shopper** cuts the count in a specific region. The honest output is a per-slot unknown, not a lower count.
- **Edge products** clipped by the frame. Counting them is defensible; silently dropping them looks like a gap.
- **Reflections in glass coolers** create phantom detections; E03's hand audit found cooler doors to be the worst single failure mode for gap flags, and the same applies to counts.

## 6. Limitations

- No measurement exists. Every number in this study is a design rule, not an observed error.
- The stability window and visibility gate thresholds are unset; they must be chosen on validation data, not on the test set, and the choice recorded in `experiments.csv`.
- The protocol assumes a static shelf during the clip. A shopper actively removing products makes a single snapshot the wrong output, and that case is out of scope for the first pilot.

## 7. Decision

Counting contract and video snapshot semantics adopted as stated in §5.1 and §5.2. Implementation must expose the three states and the observation metadata, or the dashboard cannot honestly label a number (feeds R09).

Rejected: any design that stores a bare integer per SKU without observation context, and any design that sums frame counts.

## 8. Remaining questions

1. What is the acceptance threshold for merged-box undercount, expressed as count error per SKU? Owner: repository owner and store, after a manual baseline (Q03).
2. How long may an observation stay `stale` before the dashboard must hide it? Owner: R09 owner.

## 9. Sources

- E02, E03, E05 rows in [evidence.csv](evidence.csv) and the repository links in [01-existing-solutions.md](01-existing-solutions.md).
- PLAN §5.1 (counting unit), §6.2 (video metrics), §7 (count targets).

## 10. Reproducibility

Protocol only; no run. When measured, each run gets an `experiments.csv` row with the gate thresholds, stability window and the count-error table, plus a per-subgroup breakdown as PLAN §7.1 requires.

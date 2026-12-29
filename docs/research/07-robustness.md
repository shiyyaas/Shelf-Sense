# R07 — Robustness and failure catalogue

**Status:** blocked
**Date:** 2026-12-29
**Work package:** R07
**Track:** B
**Depends on:** R04–R06
**Blocking input:** store imagery across real conditions, which needs R02 access.

## 1. Question

Which real conditions break the whole method — lighting, glare, distance, angle, occlusion, similar packaging, duplicate frames, unfamiliar products — and how badly?

## 2. Prior work and repository context

Failure modes are already known in outline from [06-shelf-arrangement.md](06-shelf-arrangement.md) and the hand audit behind it: cooler-door reflections, steeply angled stacked boxes, thin overlapping packs, signage in front of the shelf, and products cut by the photo edge. What is missing is a controlled test grid with counts.

## 3. Search method

Deferred. The conditions to test are fixed in advance by PLAN §6.4 so the grid is not invented after seeing results.

## 4. Evidence and quality

| ID | Source | Failure mode named | Label |
|---|---|---|---|
| E03 | Shelf Gap Detection | cooler doors, angled stacks, thin packs, signage, edge gaps | repository-reported |
| E05 | retail-shelf-monitor | `max_det` cap silently truncating dense detections | repository-reported |

## 5. Results

No measurements. The catalogue below is the pre-registered grid; every cell gets a count of images and an error breakdown once data exists.

| Condition | Levels | Minimum images per level |
|---|---|---|
| Lighting | even, glare, shadow, mixed | 20 |
| Angle | front, oblique < 30°, oblique > 30° | 20 |
| Distance | close (pack fills > 25% height), medium, far | 20 |
| Occlusion | none, partial slot, whole row | 20 |
| Packaging similarity | distinct, near-identical pair | 20 |
| Familiarity | target SKU, unknown SKU, stale packaging | 20 |
| Framing | full bay, cut row, cut slot | 20 |

## 6. Limitations

The grid is a design. Without store imagery it can only be filled with synthetic transforms, which PLAN §6.4 requires to be reported separately because synthetic glare is not store glare.

## 7. Decision

No decision. R07 cannot close before R04–R06 produce a working pipeline to stress.

## 8. Remaining questions

1. Is there enough imagery per cell, or must the grid be reduced to three conditions? Owner: R07 owner, after the first capture session.
2. Do synthetic transforms predict real degradation well enough to be worth reporting at all? Owner: R07 owner.

## 9. Sources

- E03, E05 rows in [evidence.csv](evidence.csv).

## 10. Reproducibility

When run, each cell records image counts, capture session ids and the error breakdown by cause and severity, with examples kept out of the repository unless approved and non-identifiable.

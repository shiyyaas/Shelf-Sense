# R02 — Field requirements

**Status:** blocked
**Date:** 2026-12-29
**Work package:** R02
**Track:** B
**Depends on:** R01 (complete)
**Blocking input:** store contact, permission and staff time. Owner: repository owner (Q01).

## 1. Question

What does the intended retailer actually need from a shelf inspection, and what would make it worth using: which shelves, which SKUs, how often, from what distance, and with what tolerance for error and delay?

## 2. Prior work and repository context

CORE.md states the problem in general terms (manual inspection is slow and error-prone). It contains no store, no SKU list, no camera and no tolerance. [01-existing-solutions.md](01-existing-solutions.md) shows the field builds detection without requirements, which is why none of the scanned systems reports a workflow measurement.

## 3. Search method

Not started. The capture protocol below is written in advance so the first store visit collects usable data instead of anecdotes.

## 4. Evidence and quality

No sources yet. Requirements must come from observation and interview at the store, not from literature.

## 5. Results

Nothing measured. What is ready is the capture and interview protocol:

- **Manual baseline:** time one associate's normal bay check with a stopwatch, on at least three bays, and record what they look at and what they write down.
- **Geometry:** capture distance, phone or fixed camera, resolution, typical angle, shelf height, and whether the view is ever obstructed by stock cages or shoppers.
- **Catalogue:** the proposed 10–20 SKUs with packaging photos, including at least two near-identical variant pairs, plus each SKU's pack facing width.
- **Layout:** whether a planogram exists per bay, in what format, and how often it changes.
- **Tolerance:** how many false low-stock alerts per bay per day would make staff ignore the system, and how stale a count may be before it is useless.
- **Workflow:** who would review results, on what device, and at what time of day.

## 6. Limitations

Everything downstream of R02 — the count target, the slot benchmark, the dashboard workflow and the pilot design — currently rests on proposals in PLAN §7, not on store input. Until R02 exists, every acceptance threshold is provisional by definition.

## 7. Decision

Gate G1 is passed for Track A only and recorded as **blocked** for Track B. No real-store claim may be made in the meantime (PLAN §10).

## 8. Remaining questions

1. Which store, and is written permission available? (Q01)
2. Is a planogram obtainable, and in what format? (R06 question 1)
3. What is the tolerable false-alert rate? (Q03)
4. What annotation capacity exists? (Q04)

## 9. Sources

None. This package cannot be answered from documents.

## 10. Reproducibility

The interview script and capture checklist will be committed with the study once written, so the same questions are asked at every store and results are comparable across bays.

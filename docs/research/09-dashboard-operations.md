# R09 — Dashboard and operations

**Status:** blocked
**Date:** 2026-12-29
**Work package:** R09
**Track:** B
**Depends on:** R05, R06, R08
**Blocking input:** a working pipeline, a real bay and staff time to run workflow tests. Owner: repository owner (Q01, Q02).

## 1. Question

Can the dashboard present trustworthy observations, history and low-stock notifications without misleading staff about what is known and what is only visible?

## 2. Prior work and repository context

CORE.md requires upload, product management, detection results, shelf-condition monitoring, inventory insights, low-stock notifications, visual analytics and history. [05-counting.md](05-counting.md) fixes three observation states and [06-shelf-arrangement.md](06-shelf-arrangement.md) fixes six slot states, so the dashboard's vocabulary is already constrained by research rather than free.

## 3. Search method

Not started for workflow testing. The interface claims of E01, E02 and E03 were read in R01 for the vocabulary they use, not for their usability.

## 4. Evidence and quality

| ID | Source | Interface pattern | Label |
|---|---|---|---|
| E01 | Retail Shelf Object Detector | upload plus per-class count table | repository-reported |
| E02 | Smart Retail Inventory Monitoring | dashboard showing visible movement events and blocking state | repository-reported |
| E03 | Shelf Gap Detection | bay-level gap count and a "restock task" object with priority | repository-reported |

## 5. Results

The design requirements that follow from the studies, and which the workflow test must check:

1. Every displayed number is labelled with its source: visible on shelf (measured), not assessable, or stale with a timestamp. No unqualified "stock".
2. Empty and low slots are shown as actionable items tied to a bay and a slot id, not as an abstract count.
3. A blocked or stale observation is visible as such on the shelf view rather than silently dropping to zero.
4. Low-stock alerts are deduplicated per bay and product, with the observation that triggered them linked.
5. A correction by staff (this slot is actually fine) is recorded, because corrections are the most honest error signal available and feed R07.

The measurement is the manual-vs-assisted comparison in PLAN §7 (workflow row): median time per bay, corrections, and whether the reviewer trusted the output enough to act.

## 6. Limitations

Nothing tested. The vocabulary requirements are inferred from protocol studies; whether they help a store associate or merely satisfy the protocol is a question only a real session answers.

## 7. Decision

No decision. Blocked on pipeline and store access.

## 8. Remaining questions

1. How long may a stale observation remain visible before it must be hidden or marked unusable? ties to [05-counting.md](05-counting.md) question 2.
2. Should alerts be in-app only for the pilot, or is email/SMS required to test delivery? Owner: repository owner, before G4.

## 9. Sources

- E01, E02, E03 rows in [evidence.csv](evidence.csv).

## 10. Reproducibility

When run, the workflow test records task times, correction counts and the exact vocabulary shown on screen, so a later redesign can be compared against a baseline instead of an opinion.

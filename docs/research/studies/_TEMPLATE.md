# Study template

Copy this file to `docs/research/NN-name.md` and delete the guidance lines. A study that omits a section is incomplete and its gate stays open.

---

# RN — Title

**Status:** complete / partial / blocked
**Date:**
**Work package:** RN
**Track:** A (public data) or B (field study)
**Depends on:** the packages this study consumed
**Related:** links to other studies and to `decisions.md` entries

## 1. Question

The exact question, narrowed to something answerable. If it changed while researching, say how and why.

## 2. Prior work and repository context

What this repository already held (CORE.md requirements, prior studies, decisions) and what the outside literature or codebase says. Link, do not restate at length.

## 3. Search method

Sources searched, queries, dates, and the numbers: found, screened, excluded, included. Reference the rows in `search-log.csv`.

## 4. Evidence and quality

Table of included sources with the six quality scores and the evidence label. Every source here has a row in `evidence.csv`. State which claims are published, repository-reported, measured by ShelfSense, or still a hypothesis.

## 5. Results

Findings with units and conditions. Separate measured numbers from quoted numbers. A benchmark taken from a paper is never presented as a ShelfSense result.

## 6. Limitations

What the evidence cannot support, including dataset domain, sample size, single-seed runs, hardware differences and licence restrictions.

## 7. Decision

The decision, its alternatives and its link into `decisions.md` (D-number). If nothing could be decided, say so and record the blocking input.

## 8. Remaining questions

Numbered questions with the owner who must answer them.

## 9. Sources

Full citations with URL, version or commit, access date and reuse terms.

## 10. Reproducibility

Commands, configs, environment pins, artifact paths and the `experiments.csv` rows this study produced.

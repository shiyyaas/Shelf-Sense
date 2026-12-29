# R00 — Research toolchain and CI

**Status:** complete
**Date:** 2026-12-29
**Work package:** R00
**Track:** A
**Depends on:** —
**Related:** [PLAN.md](PLAN.md) §11, [schemas/README.md](schemas/README.md), risk K12

## 1. Question

Can a research run be reproduced later, and can its artifacts be validated without a human remembering to check them?

## 2. Prior work and repository context

Revision 1 of the plan listed the expected CSVs and studies but no schema, no validation and no owner, so the artifacts could drift from the protocol without anyone noticing. AGENTS.md in parallel requires that builds and validation run remotely through GitHub Actions rather than on the owner's machine. Both needs point at the same thing: a deterministic check that runs on every push.

## 3. Search method

Not a literature question. Two documentation sources were consulted: the GitHub Actions documentation on hosted-runner capabilities (to state the GPU constraint correctly) and the JSON Schema 2020-12 specification for the two manifest schemas.

## 4. Evidence and quality

No `evidence.csv` rows: this study produces tooling, not findings about retail vision. The GitHub runner statement is sourced directly from vendor documentation (see §9).

## 5. Results

Delivered:

| Artifact | Purpose |
|---|---|
| `evidence.csv` | One row per source, with six quality scores and an explicit licence status. |
| `search-log.csv` | One row per query per source, with counts and exclusion reasons. |
| `experiments.csv` | One row per run including `failed` and `blocked`, so dead ends are recorded. |
| `schemas/README.md` | Column-by-column definition of all three CSVs. |
| `schemas/manifest.schema.json` | Dataset manifest: licence, commercial_use, classes, splits, checksum, sharing. |
| `schemas/planogram.schema.json` | Slot-level expected layout with normalised polygons, used as slot truth. |
| `studies/_TEMPLATE.md` | Required shape of a study. |
| `scripts/check_research_docs.py` | Deterministic validator, exit code 1 on any defect. |
| `.github/workflows/research-checks.yml` | Runs the validator on every push and pull request. |

What the validator enforces: exact CSV headers and column order; `E<digits>` evidence ids with no duplicates; allowed evidence labels and 0/1/2 scores; `YYYY-MM-DD` dates; integer counts that add up; an exclusion reason whenever something was excluded; a `primary_result` for any completed or failed experiment; required sections in every study; every `E` id cited by a study must exist in `evidence.csv`; no broken relative links; no binary media in the research tree; no credential-shaped strings in tracked research files; both JSON schemas parse.

Two deliberate design choices:

- **The check is offline.** It does not fetch external URLs, because a remote site's outage would fail the build for a reason that has nothing to do with the repository. External sources are verified by hand and the access date is recorded in `evidence.csv`.
- **Blocked is a first-class state.** `experiments.csv` accepts `status=blocked`, so an unrun experiment is visible in the artifact rather than disappearing from view.

## 6. Limitations

- The validator checks shape, not truth. A confident wrong number passes CI; that is what the evidence labels and the study template are for.
- No training or image-processing pipeline is pinned yet, because no model run exists. Pinning a container image and lockfile is required at the first real experiment (PLAN §6.1) and is deliberately not done speculatively.
- The workflow runs on a standard CPU runner. It validates artifacts only; it does not and cannot train.

## 7. Decision

Toolchain accepted as the research baseline; gate **G0 closed**.

## 8. Remaining questions

1. Which container image and lockfile become the pinned research environment for experiments? Owner: R04 owner, at the first run.
2. Should the validator ever perform live link checking on a schedule (separate from push CI)? Owner: repository owner, only if link rot becomes a real problem.

## 9. Sources

- GitHub Docs. *About larger runners* and *About GitHub-hosted runners* (GPU-powered larger runners require a paid Team or Enterprise plan). <https://docs.github.com/en/actions/using-github-hosted-runners/using-larger-runners/about-larger-runners>
- JSON Schema. *2020-12 specification*. <https://json-schema.org/draft/2020-12/schema>

## 10. Reproducibility

- Run locally: `python3 scripts/check_research_docs.py` from the repository root.
- CI: `.github/workflows/research-checks.yml`, which is the authoritative result. A local pass without a CI pass is not a pass, per AGENTS.md.

# R06 — Shelf arrangement: empty slots and misplaced products

**Status:** protocol design complete; measurement blocked
**Date:** 2026-12-29
**Work package:** R06
**Track:** A for the method, B for the annotated slot benchmark
**Depends on:** R02, R03, R04
**Related:** [PLAN.md](PLAN.md) §6.3 and §7, [01-existing-solutions.md](01-existing-solutions.md), decisions D06, risks K06 and K08

## 1. Question

How can ShelfSense say "this slot should hold product X and it is empty" or "this product is in the wrong slot", reliably enough to be useful, from a photo?

## 2. Prior work and repository context

CORE.md names empty shelf spaces and misplaced products as core features. This is the part of the system with the weakest public evidence: R01 found **zero** implementations that detect misplacement against a planogram, and the one measured gap detector reached 27% hand-audited precision.

## 3. Search method

R01 scan plus the `shelf gap detection` and `on-shelf availability` queries (24 and 19 results, first page screened). No academic sweep of planogram-compliance literature was completed, which is recorded as a gap requiring a second round.

## 4. Evidence and quality

| ID | Source | Evidence | Label |
|---|---|---|---|
| E03 | shelf-gap-detection-yolov8-sku110k | gap F1 0.597 vs box-derived reference; 27% precision in a 25-photo hand audit (41/152 flagged gaps real); recall roughly 41 of 49 visible gaps | repository-reported |
| E05 | retail-shelf-monitor | derives OSA ratio from row clustering; no independent audit | repository-reported |
| E06 | SKU-110K | no gap or slot labels exist in the dataset | published |

## 5. Results

### 5.1 Why box-derived gap rules are not enough

The measured evidence is unambiguous. Two graders agree closely with each other and both are wrong about the shelf:

- Running the same row-and-gap rules on the *annotated boxes* produces 14,459 "reference" gaps. A detector reproduces that reference at F1 0.597. Both numbers describe **agreement between a rule and its own logic**, not shelf state.
- A human audit of 25 photos finds that of 152 flagged gaps, 41 are genuinely empty slots. The other 111 are cooler-door frames, angled stacked boxes, thin overlapping packs, and signage in front of the shelf.
- Precision concentrates by scene type: on plain shelves and pegboards most flags are real (43% even including the three worst photos), which means the method is not worthless — it is **scene-conditional**.
- Interior gaps only. Empty space at the left or right edge of a photo is structurally invisible to the rule, and that is where an end-of-row out-of-stock hides.

Conclusion: without slot truth, a gap rule measures its own geometry. That is the pseudo-label failure PLAN §6.3 forbids, and it is worth stating that a published implementation fell into it while reporting honest numbers.

### 5.2 Slot-truth method

ShelfSense evaluates against explicit slots, defined in [schemas/planogram.schema.json](schemas/planogram.schema.json): each slot has an id, an expected SKU, a capacity in facings, and a normalised polygon. For each slot in each observation, the classifier decides one of:

| Slot state | Rule |
|---|---|
| `occupied` | accepted facings inside the polygon reach capacity, and the majority class matches the expected SKU |
| `low` | accepted facings inside the polygon are below capacity but above zero, matching the expected SKU |
| `empty` | assessable polygon, zero accepted facings of any class inside it |
| `misplaced` | assessable polygon whose dominant class is not the expected SKU |
| `obstructed` | the polygon fails the visibility gate (occluder, blur, resolution) |
| `not_assessable` | no planogram for this bay, or the bay is out of frame |

Two rules keep this honest. First, `empty` requires an *assessable* polygon: a shutter, a trolley or a shopper in front of a slot yields `obstructed`, never `empty`. Second, `misplaced` is only claimed when the competing class is confidently identified; otherwise the state is `not_assessable`, because a false "wrong product" claim sends staff to fix nothing.

Geometry that the method needs, in order of preference:

1. Planogram polygons supplied by the store, one per slot, versioned with `valid_from`. This is the only source that supports misplacement at all.
2. Hand-drawn bay polygons from a reference photo, with rows detected by chaining. Weaker: rows follow the shelf edges, not the merchandise, and break on angled photos.
3. Detector-derived rows and gaps. Retained only as a triage feature for bays with no planogram, never as truth.

### 5.3 Staged targets

PLAN §7 sets the working target at slot F1 ≥ 0.85 and stages it because of the 27% evidence. The staging in practice:

- **Stage 1 (triage):** interior/edge gap flags used only to tell a human "look here", with precision ≥ 0.60 measured against human slot labels on plain shelves. Recall reported, not optimised blindly.
- **Stage 2 (slot truth):** per-slot state F1 ≥ 0.85 against planogram or human slot annotation, reported separately for `empty` and `misplaced`.
- **Stage 3 (scope):** cooler doors, hanging displays and clip strips are declared out of scope for the first pilot unless a dedicated scene classifier is built and validated.

Stage 1 may be reported only with the word "triage" attached, and never in a dashboard that words the result as stock.

### 5.4 Planogram staleness is a first-class failure

Most "misplaced" errors in a real store come from a planogram that no longer matches the shelf, not from a model error. Every planogram carries `valid_from`, and the system must refuse to claim misplacement when the planogram for that bay is older than the observation by more than an agreed interval, returning `not_assessable` with a "layout may be stale" reason instead. This turns a silent false alarm into an actionable data-maintenance task.

## 6. Limitations

- No annotated slot benchmark exists yet; nothing in §5.2 has been run.
- The planogram schema is designed but unused, so its usability for real bay geometry is unproven.
- Misplacement has no public baseline at all, so even a good result cannot be compared with anyone.
- The planogram-compliance academic literature was not swept; the method may be reinventing a documented approach.

## 7. Decision

- **D06 — slot truth comes from planograms or human slot annotation, never from detector-derived gaps.**
- Slot states, the assessability rules and the stale-planogram refusal are adopted as the R06 contract.
- Gap rules survive only as a triage feature for bays without a planogram, and only under the "triage" wording rule.

## 8. Remaining questions

1. Can the store produce a planogram per bay in a usable form (Excel, printout, PIM export)? Owner: repository owner with the store, before G2. Without it, misplacement is not delivered.
2. What interval makes a planogram "stale" for the refusal rule? Owner: repository owner with the store, before G2.
3. Is a scene classifier (cooler door, hanging display) worth building before the pilot, or is scope exclusion cheaper? Owner: R06 owner, after Stage 1 results.

## 9. Sources

- AbhayJuloori, *Shelf Gap Detection*, commit `bb7b55bc93f1`: results and hand-audit tables, limitations section. <https://github.com/AbhayJuloori/shelf-gap-detection-yolov8-sku110k>
- rickhaile, *retail-shelf-monitor* (OSA ratio and row clustering). <https://github.com/rickhaile/retail-shelf-monitor>
- Goldman et al. (2019), SKU-110K: dataset has no gap or slot labels. <https://arxiv.org/abs/1904.00853>

## 10. Reproducibility

- Planogram schema: [schemas/planogram.schema.json](schemas/planogram.schema.json).
- Evidence rows `E03`, `E05`, `E06`.
- When measured, the run records: planogram version, slot-label source, annotator ids for the agreement subset, and per-state precision/recall/F1 with the count of assessable slots.

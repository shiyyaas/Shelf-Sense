# R18 — Existing end-to-end shelf monitoring systems

**Status:** complete (public sources only; no vendor system was trialled)
**Date:** 2026-12-29
**Work package:** R18
**Track:** A (public sources)
**Depends on:** R01 (open-source scan), R04 (detector selection)
**Related:** [decisions.md](decisions.md) D14, [risks.md](risks.md) K17, [01-existing-solutions.md](01-existing-solutions.md)

## 1. Question

Do complete shelf-monitoring products already exist, and if so, which of their parts
can ShelfSense reuse legally instead of building them?

R01 asked this about GitHub repositories and answered "almost none are licensed".
This study widens the question to commercial products and to the component layer
(annotation, dataset curation, serving), where reusable permissively-licensed
software does exist.

## 2. Prior work and repository context

- R01 screened 19 repositories in detail (195 scanned) and found three near-misses,
  none reusable: no licence on two, MIT code over non-commercial SKU-110K data on
  the third. It also recorded that no public implementation detects misplacement
  against a planogram.
- R04 excluded the Ultralytics toolchain (AGPL-3.0) for a closed product, which
  removes the default stack of nearly every shelf repository.
- D07 recorded "do not reuse code" for those three repositories.

## 3. Search method

Commercial vendors were found from search engines and vendor sites; each was read
for what it claims to do, how it captures images, and how it is deployed. Component
licences were verified through the GitHub API rather than from memory. Rows are in
[search-log.csv](search-log.csv) under study R18.

## 4. Evidence and quality

| ID | Source | Label | Licence | Use |
|---|---|---|---|---|
| E44 | Trax Retail | vendor-reported | closed | commercial comparison |
| E45 | Focal Systems | vendor-reported | closed | commercial comparison |
| E46 | SymphonyAI Retail | vendor-reported | closed | commercial comparison |
| E34 | `the-ones-ai/shelfsense` (HF) | repository-reported | AGPL-3.0 | closest open analogue |
| E47 | Label Studio | repository-reported | Apache-2.0 | reusable annotation tool |
| E48 | FiftyOne | repository-reported | Apache-2.0 | reusable dataset curation |
| E49 | Supervision | repository-reported | MIT | reusable drawing utilities |
| E50 | ONNX Runtime | repository-reported | MIT | reusable inference runtime |
| E51 | OpenCV | repository-reported | Apache-2.0 | reusable image and video I/O |

Vendor pages are marketing material. Every capability below is *claimed*, not
verified, and none was tested.

## 5. Results

### 5.1 Commercial products

| Product | Claimed capability | Capture | Deployment | Reusable? |
|---|---|---|---|---|
| Trax (now merged with FORM) | shelf execution, planogram compliance, on-shelf availability, AR-assisted field app | phone photos by field staff, plus image recognition service | hosted service | no — closed, per-store commercial contract |
| Focal Systems | continuous shelf availability from shelf-edge cameras, replenishment tasks | dedicated cameras per shelf, deployed per store | on-premise hardware plus hosted analytics | no — hardware plus service |
| SymphonyAI Retail | shelf intelligence, planogram optimisation, assortment and promo decisions | mixed: images, POS, supply data | hosted enterprise suite | no — closed enterprise suite |

Two things follow. First, the market exists and buyers exist, which supports the
problem statement in CORE.md rather than challenging it. Second, all three sell a
*service around the model*, not the model: capture hardware, field workflows,
planogram ingestion and reporting. A student-scope product competes on none of that
and should not try.

The commercial products also confirm a design choice already made in R05: they
report on-shelf availability, not inventory. That matches the measurement boundary
in PLAN §1.

### 5.2 The closest open analogue

`the-ones-ai/shelfsense` on the Hub is a family of YOLO checkpoints for exactly this
problem: class 0 `Empty-Space`, class 1 `Reduced`, class 2 `object`, trained on
SKU-110K plus Roboflow data plus pseudo-labels, with a `production/best.pt`. It is
the most direct evidence that the scope is buildable with small models.

It is not reusable here:

- **Licence.** The repository is AGPL-3.0 and declares Ultralytics YOLO11/YOLO26 as
  base models. Serving it to a retailer would trigger AGPL obligations, which is the
  same objection that excluded Ultralytics in R04 (D05).
- **Name.** It is also called ShelfSense. Two unrelated products with the same name
  in the same niche is a real confusion risk for a project that will be demonstrated
  and possibly published; the name needs a check before any public release (K17).

What is worth copying is the *class schema*: products, empty space and reduced
facings as separate classes is a cleaner encoding of CORE.md than inferring gaps
from product boxes alone. R06 already models the same distinction with slot states;
this is independent confirmation that the distinction is the right one.

### 5.3 Reusable components

The parts of a shelf-monitoring product that ShelfSense does **not** need to write:

| Layer | Component | Licence | Why it fits |
|---|---|---|---|
| Annotation | Label Studio | Apache-2.0 | box and polygon labelling, self-hosted, no per-seat cost |
| Dataset curation | FiftyOne | Apache-2.0 | browsing, dedup, quality checks over COCO-style datasets |
| Drawing | Supervision | MIT | box and label rendering if the project's own overlay is not enough |
| Inference | ONNX Runtime | MIT | already the serving runtime (ADR-001) |
| Capture | OpenCV | Apache-2.0 | files, devices, RTSP through one API (R17) |
| API | FastAPI | MIT | typed request/response, OpenAPI docs for free |

Verified licences, not assumed: Apache-2.0 for Label Studio, FiftyOne and OpenCV;
MIT for Supervision, ONNX Runtime and FastAPI.

### 5.4 What must be built here

Everything between "a model produced boxes" and "a store manager sees which bay is
low" is project-specific and does not exist in a reusable form:

1. the product catalogue and the mapping from model output to a product;
2. the shelf layout (planogram) model and slot states;
3. the visible-versus-actual stock separation (R05);
4. the observation history and the freeze-on-blocked-view rule;
5. the notification rules and their false-alarm budget;
6. the dashboard and its vocabulary (R09).

That is a small application, not a research problem, and no existing system gives it
away.

## 6. Limitations

- Vendor claims were not tested; no trial, no pricing, no contract terms reviewed.
- `the-ones-ai/shelfsense` weights were not downloaded or evaluated, because
  evaluating an AGPL model does not change the licensing conclusion and would add
  another unlicensed dependency to CI.
- Component licences were read from repository metadata; the licence *text* governs,
  and a legal review is still required before distribution.
- Only three commercial vendors were examined; the market has others.

## 7. Decision

- **D14 — build the application, reuse the components.** No existing end-to-end
  system can be adopted. The reusable parts are the permissive components in §5.3
  and, separately, licence-clean model weights (R16). The application layer in §5.4
  is ShelfSense's own work and is small.

Rejected: adopting an AGPL shelf project as a base (licence), and buying a
commercial service (out of scope, and it would not be ShelfSense).

## 8. Remaining questions

1. Is the name "ShelfSense" free to use for this project, given an existing model
   family of the same name? (owner)
2. Is the dashboard distributed to a retailer or kept internal? This decides how
   much AGPL exposure matters at all. (owner, Q05)

## 9. Sources

- E44 Trax, https://traxretail.com/ — accessed 2026-12-29.
- E45 Focal Systems, https://focalsystems.com/ — accessed 2026-12-29.
- E46 SymphonyAI Retail, https://retail.symphonyai.com/ — accessed 2026-12-29.
- E34 `the-ones-ai/shelfsense`, https://huggingface.co/the-ones-ai/shelfsense —
  accessed 2026-12-29. AGPL-3.0.
- E47 Label Studio, https://github.com/HumanSignal/label-studio — Apache-2.0.
- E48 FiftyOne, https://github.com/voxel51/fiftyone — Apache-2.0.
- E49 Supervision, https://github.com/roboflow/supervision — MIT.
- E50 ONNX Runtime, https://github.com/microsoft/onnxruntime — MIT.
- E51 OpenCV, https://github.com/opencv/opencv — Apache-2.0.

## 10. Reproducibility

Licence checks used the GitHub REST API on 2026-12-29:

```bash
curl -s -H "Authorization: Bearer $GITHUB_TOKEN" \
  https://api.github.com/repos/HumanSignal/label-studio | jq .license.spdx_id
```

No experiment rows are produced by this study; it is a screening study. The vendor
table is a reading of public pages on the access date and will drift.

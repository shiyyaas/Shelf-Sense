# R10 — Deployment, governance and cost

**Status:** partial (licence matrix complete; cost and target-hardware benchmark blocked)
**Date:** 2026-12-29
**Work package:** R10
**Track:** A for licences, B for cost and deployment
**Depends on:** R02, R03, R04, R08
**Blocking input:** target device, store environment and GPU runner decision (D03, Q02, Q06).

## 1. Question

Can ShelfSense be deployed, maintained and operated affordably, securely and reproducibly under real-store conditions, and is every asset in it legally usable?

## 2. Prior work and repository context

[04-detector-selection.md](04-detector-selection.md) resolved the framework licence question; [03-datasets.md](03-datasets.md) resolved the dataset question. What remains is the operational envelope: hardware, latency on that hardware, running cost and data protection.

## 3. Search method

Licence terms were read from official repositories and project pages on 2026-12-29 (`search-log.csv`, study `R04`). Cost and hardware figures are not researched yet; no vendor quotes were gathered.

## 4. Evidence and quality

| Asset | Verified terms | Commercial use | Source |
|---|---|---|---|
| SKU-110K | academic, non-commercial only | no | E06 |
| RPC | CC BY-NC-SA 4.0 | no | E07 |
| Products-10K | unclear | unknown | E08 |
| Ultralytics YOLO | AGPL-3.0 | only with disclosure or paid licence | E09 |
| YOLOv9/v7/v6 | GPL-3.0 | only with disclosure | E13–E15 |
| YOLOX / RT-DETR / RF-DETR / MMDetection / NanoDet | Apache-2.0 | yes | E10–E12, E16, E17 |
| Reference repositories | none (2 of 3) | no | E01, E02, E05 |

## 5. Results

### 5.1 Licence matrix verdict

A ShelfSense deployment that ships to a retailer is legally constructible **only** on the Apache-2.0 branch with store-captured data. Every public dataset that supplies shelf imagery or fine-grained identity is non-commercial, and the most convenient detector framework is AGPL. The two constraints happen to push in the same direction: the product must run its own licensed model on its own captured data, which is what a real deployment needs anyway.

### 5.2 Training and build envelope

AGENTS.md requires official builds, research builds and releases to run remotely through GitHub Actions. GitHub-hosted standard runners have no GPU; GPU-capable larger runners require a paid Team or Enterprise plan, and self-hosted runners need owner-provided hardware. The consequence is concrete: **training is currently not runnable at all**, because the only compliant remote path requires a decision the owner has not yet made (D03). Recording this as a blocker is the correct outcome; quietly training on a laptop would violate AGENTS.md.

### 5.3 Cost lines to fill

| Line | Basis | State |
|---|---|---|
| Capture device | existing phone vs fixed camera | unknown, needs Q02 |
| Annotation | hours per image × four label types × images (R03 §5.4) | unknown, needs Q04 |
| Training compute | GPU runner minutes or external service | blocked by D03 |
| Serving hardware | store PC CPU vs GPU | unknown, needs Q02 and Q06 |
| Storage | images retained per bay per week × retention period | unknown, policy decision |
| Licences | Apache-2.0 branch costs nothing; Ultralytics commercial licence is the avoided cost | resolved for Apache-2.0 |

### 5.4 Security and data protection for the pilot

- Uploads restricted to image and video types with a size and duration cap, validated by header rather than extension.
- Stored under generated ids; original filenames never used as paths.
- No images in logs, artifacts or the repository; only aggregate results and approved non-identifiable examples. Enforced by the CI check for binary media.
- Faces are not a target: if a person appears in a capture, the frame is excluded from committed examples.
- Retention and deletion policy agreed with the store before the first capture, not after.

## 6. Limitations

- No cost figure is estimated, because any number would be invented. The lines above are the structure, not an estimate.
- Latency on the real target device is unmeasured; cloud GPU figures from published work say nothing about a store PC.
- The deployment model (local vs hosted) is undecided (R08).

## 7. Decision

- The **licence matrix is accepted as the deployment gate**: Apache-2.0 code plus store-captured data is the only combination cleared for a retailer.
- Training remains blocked under D03 until the owner chooses a remote GPU path.
- No release is published without an owner request, per AGENTS.md.

## 8. Remaining questions

1. Which remote GPU path? (D03)
2. What is the target device and is CPU-only acceptable? (Q02, Q06)
3. What retention period does the store require for shelf imagery? Owner: repository owner with the store, before G2.

## 9. Sources

- E06–E17 rows in [evidence.csv](evidence.csv).
- GitHub Docs, *About larger runners* (GPU runners require a paid plan). <https://docs.github.com/en/actions/using-github-hosted-runners/using-larger-runners/about-larger-runners>

## 10. Reproducibility

Licence checks are repeatable from repository metadata. Cost and latency entries will be added with date, currency and source quote when they exist; an unsourced cost number is not accepted into this table.

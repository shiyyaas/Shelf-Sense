# R13 — Remote training infrastructure

**Status:** complete for the workflow; GPU execution blocked on credentials
**Date:** 2026-12-29
**Work package:** R13 (resolves the training half of D03)
**Track:** A
**Depends on:** R03, R04
**Related:** [04-detector-selection.md](04-detector-selection.md), [10-deployment.md](10-deployment.md), risks K04 and K11

## 1. Question

Can ShelfSense train a detector reproducibly on a free remote GPU, without buying capacity and without compiling on the owner's machine, and can a run survive the provider's session limit?

## 2. Prior work and repository context

[10-deployment.md](10-deployment.md) recorded training as blocked: standard GitHub-hosted runners are CPU-only and GPU-capable larger runners require a paid plan. AGENTS.md forbids building on the owner's laptop. That left D03 unresolved and every fine-tuning experiment unrun.

## 3. Search method

Vendor documentation was read directly rather than inferred from tutorials, because quota and session limits are exactly the numbers that blogs get wrong. Three providers were compared and one was rejected on terms rather than on capacity.

## 4. Evidence and quality

| Provider | Free GPU | Session cap | Automation | Verified terms |
|---|---|---|---|---|
| Kaggle Notebooks | P100 1× or T4 2×, **30 h/week** quota (can be higher) | 12 h CPU/GPU, 9 h TPU; 60 min idle stop | API-drivable (`kaggle` CLI push/pull), private kernels | E19, E20 |
| Google Colab (free) | Heavily restricted, type varies | At most 12 h, limits unpublished | **Terms disallow driving runtimes outside the notebook UI** | E21 |
| Lightning AI | Free tier is CPU-only | 4 h restart on free studios | n/a without paying | E22 |
| GitHub-hosted runners | None on standard runners | 6 h job cap | Full CI integration | E19-adjacent, see [10-deployment.md](10-deployment.md) §5.2 |

## 5. Results

### 5.1 Decision

**Kaggle is the training backend.** It is the only free tier that combines a stated quota, a documented session cap, and terms that permit programmatic execution. Colab is rejected on terms, not on hardware: a workflow that logs in, mounts, and drives a runtime outside the notebook UI is exactly what its FAQ lists as terminable. Lightning's free tier has no GPU at all.

GitHub Actions keeps its existing role: tests, validation, CPU benchmarks, artifacts. It does not train.

### 5.2 Workflow as implemented

`training/kaggle/` contains a script kernel rather than a notebook, so the run is a file in version control and not a cell history:

- `kernel-metadata.json` declares `enable_gpu: true`, `kernel_type: script` and the dataset mount.
- `train.py` clones YOLOX at a **pinned commit** (`419778480ab6ec0590e5d3831b3afb3b46ab2aa3`, tag 0.3.0, Apache-2.0), generates the `Exp` file from the dataset's class count, and calls the official `tools/train.py`. Training is wrapped, not reimplemented.
- **Checkpoint recovery:** YOLOX writes `last_epoch_ckpt.pth` every epoch and accepts `--resume`; the script adds it automatically when a checkpoint exists. This is what makes a 12-hour cap survivable — a 50-epoch run is expected to span more than one session.
- **Experiment tracking:** each run appends one row to `experiments.csv` with the pinned commit, dataset hash, seed, config, parsed COCO AP, artifact path and limitations. The parser and the CSV writer are unit tested; the values themselves are only written by a real run.
- **Artifacts:** `best_ckpt.pth` and `last_epoch_ckpt.pth` are copied to `/kaggle/working/artifacts/<experiment_id>/`, the only path Kaggle persists.

Verified before writing: the `--resume`, `-c/--ckpt` flags and `last_epoch_ckpt.pth` naming were checked in the pinned checkout, not assumed from memory.

### 5.3 What this does not solve

The workflow is written and its helpers are tested, but **no GPU run has happened**. `kaggle` needs `KAGGLE_USERNAME` and `KAGGLE_KEY` belonging to the owner, plus a dataset upload. Until then, every fine-tuning experiment stays `blocked` in `experiments.csv`, and the only measured detector numbers are CPU inference and domain shift ([14-benchmarks.md](14-benchmarks.md)).

## 6. Limitations

- Quota is demand-dependent ("30 hours or sometimes higher"), so planning uses the floor; a week with queuing may complete fewer epochs.
- Kaggle datasets mount read-only, so any conversion step must write into `/kaggle/working`.
- Session loss mid-epoch costs at most one epoch, because the checkpoint is written per epoch. Loss mid-evaluation is recovered by re-running eval only.
- Only one GPU tier is assumed. T4×2 vs P100 changes throughput but not correctness; the run records whichever it got.
- No experiment-tracking service is used. `experiments.csv` is the record, which keeps the pipeline dependency-free but gives no live dashboards.

## 7. Decision

- **D08 — Kaggle is the training backend; Colab is excluded on terms.**
- Checkpoint recovery and experiment logging are mandatory parts of any training run, not optional extras.
- Training remains **blocked** until the owner supplies Kaggle credentials; this is a credential blocker, not a technical one.

## 8. Remaining questions

1. Who provides `KAGGLE_USERNAME`/`KAGGLE_KEY`, and is uploading a derived dataset acceptable under the store agreement? Owner: repository owner.
2. Is a second seed affordable within 30 h/week, given ~12 h per 50-epoch run? Owner: R04 owner, after the first run.
3. Does the first fine-tune need the full 50 epochs, or is 20 enough to show whether the approach learns at all? Owner: R04 owner.

## 9. Sources

- E19, E20 — Kaggle Notebooks and GPU-quota documentation (30 h/week, 12 h sessions, 20 GB output, 60 min idle).
- E21 — Google Colab FAQ (12 h cap, unpublished limits, prohibited UI-bypass usage).
- E22 — Lightning AI pricing (free tier CPU-only).
- YOLOX 0.3.0, commit `4197784`, Apache-2.0: <https://github.com/Megvii-BaseDetection/YOLOX>
- Kaggle API (kernel push/pull): <https://github.com/Kaggle/kaggle-api>

## 10. Reproducibility

- Workflow: `training/kaggle/train.py`, `training/kaggle/kernel-metadata.json`.
- Helper tests: `tests/test_training_helpers.py`.
- A run is reproducible from: pinned YOLOX commit, dataset manifest hash, seed, and the `experiments.csv` row it writes.

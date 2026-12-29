# ShelfSense research — index

Entry point for ShelfSense research and the research prototype. The protocol lives in [PLAN.md](PLAN.md); this page records what exists, what is measured, what is blocked, and what the evidence supports.

## Read in this order

1. [CORE.md](../../CORE.md) — the approved product scope.
2. [PLAN.md](PLAN.md) — research protocol, revision 2.1, including execution tracks and licensing gates.
3. [12-synthesis.md](12-synthesis.md) — what the evidence establishes, and what must not be claimed yet.

## Studies

| Study | State | One-line result |
|---|---|---|
| [00 — Toolchain and CI](00-toolchain.md) | complete | Research artifacts are machine-validated in CI; G0 closed. |
| [01 — Existing solutions](01-existing-solutions.md) | complete | 19 retail-shelf repositories screened; none carries a reusable licence; no public implementation detects misplacement. |
| [02 — Field requirements](02-field-requirements.md) | blocked | Capture and interview protocol ready; needs a store. |
| [03 — Datasets and annotation](03-datasets.md) | partial | SKU-110K and RPC are non-commercial; no public dataset has slot, gap or planogram labels. |
| [04 — Detector selection](04-detector-selection.md) | partial | Ultralytics and YOLOv12 are AGPL-3.0, so the default is Apache-2.0; CPU latency and domain shift measured; fine-tuning blocked on credentials. |
| [05 — Counting](05-counting.md) | partial | Counting contract implemented and validated on synthetic scenes; video snapshot still specified only. |
| [06 — Shelf arrangement](06-shelf-arrangement.md) | partial | Slot truth from planograms; six states implemented; no real-bay measurement. |
| [07 — Robustness](07-robustness.md) | blocked | Condition grid pre-registered; needs store imagery. |
| [08 — Architecture](08-architecture.md) | partial | ADR-001: ONNX Runtime on CPU plus an observation contract; storage deferred. |
| [09 — Dashboard and operations](09-dashboard-operations.md) | blocked | Display vocabulary requirements fixed; workflow test needs real bays and staff. |
| [10 — Deployment](10-deployment.md) | partial | Licence matrix is the deployment gate; training path settled (Kaggle); CPU serving measured viable. |
| [11 — Pilot validation](11-pilot-validation.md) | blocked | Pilot pre-registered; nothing measured in a store. |
| [12 — Synthesis](12-synthesis.md) | partial | Track A synthesised and measured; G2–G6 open. |
| [13 — Training infrastructure](13-training-infrastructure.md) | complete (workflow) | Kaggle is the free training backend; resume and experiment logging implemented; GPU run blocked on credentials. |
| [14 — Measured benchmarks](14-benchmarks.md) | complete (CPU + synthetic) | 85 ms p50 at 640 px on 4 vCPU; COCO weights detect nothing on shelves; counting WAPE 0.047 with 0 false refusals. |
| [15 — Prototype](15-prototype.md) | complete (harness) | Independent modules implementing the counting and slot contracts, 54 tests, overlay output. |
| [16 — Pretrained retail models](16-pretrained-retail-models.md) | complete | The only licence-clean retail-trained detector scores mAP50 0.880 in-domain but over-counts 6.4× on another store, so fine-tune rather than ship it. |
| [17 — Camera and video capture](17-camera-video-capture.md) | complete (rendered PoC) | Uploads and optional webcam now, RTSP/ONVIF later; merging tracks keeps a pan within 10% where summing frames inflates 1.6×–10.7×. |
| [18 — Existing systems](18-existing-systems.md) | complete | Every complete product is closed or AGPL; the reusable surface is permissive components, not a system. |
| [19 — Stack and deployment](19-stack-and-deployment.md) | complete | FastAPI, SQLite WAL, server-rendered UI, ONNX Runtime (OpenVINO 1.87× faster if wanted), one host, no GPU. |
| [20 — Feasibility results](20-feasibility-results.md) | complete | Pipeline, video merge, runtimes and model integration all measured; store accuracy still blocked on store data. |
| [21 — Final recommendation](21-final-recommendation.md) | complete | The ten decision questions answered, with the conditions that gate the build. |
| [22 — YOLO versus DETR](22-yolo-vs-detr.md) | complete (Track B blocked: GPU) | Five SKU-110K fine-tunes compared under one protocol with thresholds chosen on validation and reported on a disjoint test shard. YOLO11s beats DETR-R50 on F1, counting, duplicates, speed and memory; DETR leads only on tiny-product recall. Every retail-trained checkpoint is non-commercially derived, so none may ship. [Protocol](22-yolo-vs-detr-plan.md). |

## Registers and records

- [decisions.md](decisions.md) — D01–D18 with owners, plus open questions Q01–Q08.
- [risks.md](risks.md) — K01–K20 with triggers and owners.
- [blocked-work-packages.md](blocked-work-packages.md) — the missing input for every blocked or partial package.
- [evidence.csv](evidence.csv) — 57 sources with six quality scores and a verified licence status.
- [search-log.csv](search-log.csv) — every query, with counts and exclusion reasons.
- [experiments.csv](experiments.csv) — every run, including blocked and completed ones.
- [schemas/](schemas/README.md) — column definitions plus the dataset and planogram manifest schemas.
- [assets/benchmark-cpu/](assets/benchmark-cpu/summary.md) — committed CI benchmark output and SVG charts.
- [studies/_TEMPLATE.md](studies/_TEMPLATE.md) — required shape of a study.

## Code

```
shelfsense/          research prototype (data, infer, analysis, evaluation, pipeline, CLI)
benchmarks/          CPU benchmark harness and SVG chart renderer
training/kaggle/     remote GPU training kernel (wraps pinned YOLOX)
tests/               54 tests: metrics, contracts, leakage, decode, pipeline
```

```bash
pip install -r requirements.txt
python3 -m pytest -q
python3 -m shelfsense.cli synth --out /tmp/scenes --count 4
python3 -m shelfsense.cli analyze --image /tmp/scenes/scene_001.jpg \
    --planogram /tmp/scenes/scene_001.planogram.json --detector colour --out /tmp/obs.json
python3 benchmarks/run_cpu_benchmark.py --scenes 20 --repeats 3 --out artifacts/benchmark-cpu
```

## CI

| Workflow | What it proves |
|---|---|
| `tests.yml` | 54 tests pass on a clean runner |
| `benchmark-cpu.yml` | weights match their SHA-256, the benchmark runs, summary and artifact published |
| `research-checks.yml` | research artifacts, cross-references and links are consistent |

A local pass without a CI pass is not a pass (AGENTS.md).

## Gate status

| Gate | State | Basis |
|---|---|---|
| G0 Toolchain ready | closed | `research-checks.yml` passing |
| G1 Research baseline | closed for Track A, blocked for Track B | R01, R03, R04, R13–R15 done; R02 blocked |
| G2 Data ready | open | needs store permission, labels and planograms |
| G3 Technical viability | **partial** | CPU inference measured viable and contracts validated on synthetic data; fine-tuned accuracy blocked on Kaggle credentials |
| G4 Implementation decision | **partial** | ADR-001 accepted for inference runtime and observation contract; storage, API and dashboard deferred by design |
| G5 Pilot readiness | open | no integrated build, no video support |
| G6 Go/no-go | open | no pilot |

## What the evidence supports today

- CPU-only serving is viable: tens to a couple of hundred milliseconds per 1,280×720 frame at 640 px (85 ms and 179 ms p50 across two CI runs of the same commit), 357 MiB peak RSS, 4 vCPU. Order of magnitude, not a device specification.
- The counting and slot contracts behave as specified under real wiring: no blocked frame produced a count, no clean frame was refused, and a refused frame is reported as coverage rather than as zero.
- Choosing Apache-2.0 detectors and excluding Ultralytics, YOLOv12 and the GPL YOLO variants from a closed product (D05).
- Treating SKU-110K and RPC as non-commercial research data only (D04).
- Requiring planogram or human slot truth for empty-slot and misplacement scoring (D06).
- Reporting gap detection as a triage signal until slot F1 is measured, because the nearest public method reaches 27% hand-audited precision.
- Refusing code reuse from the scanned repositories (D07).

## What it does not support

- Any claim about ShelfSense accuracy, shelf availability or notification reliability in a real store.
- Any fine-tuned detector result: none exists, and COCO weights detect nothing on shelf imagery.
- Any mAP, count error or slot F1 attributed to ShelfSense as a retail result. The measured numbers are latency and synthetic-pipeline behaviour; every accuracy figure belonging to another project is labelled as theirs.
- Any statement about the retailer's SKUs, because no retailer has provided a SKU list yet.

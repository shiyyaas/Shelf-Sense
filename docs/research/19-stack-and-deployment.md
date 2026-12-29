# R19 — Application stack and deployment

**Status:** complete (component research plus measured runtime comparison; no load test)
**Date:** 2026-12-29
**Work package:** R19
**Track:** A (public sources and local measurement)
**Depends on:** R08 (ADR-001), R10 (deployment), R14 (CPU benchmarks), R15 (prototype)
**Related:** [decisions.md](decisions.md) D15–D17, [risks.md](risks.md) K18–K19

## 1. Question

Which frontend, backend, database, inference runtime and hosting arrangement is the
simplest one that satisfies CORE.md — and where is the evidence thin enough that the
choice should stay reversible?

## 2. Prior work and repository context

- R08 recorded ADR-001: ONNX Runtime on CPU, plus an observation contract, with
  storage deferred.
- R10 established that licensing is the deployment gate and that CPU serving was
  measured viable.
- R14 measured 85 ms p50 at 640 px on 4 vCPU for YOLOX-S, with an honest note that
  two identical CI runs differed by about 2× on latency.
- R15 built the pipeline behind a CLI, deliberately without a web framework, so the
  framework decision stayed open.

## 3. Search method

Official documentation for each candidate framework, database and runtime, plus the
GitHub API for licence verification. Runtime performance was measured here rather
than quoted. Rows are in [search-log.csv](search-log.csv) under study R19.

## 4. Evidence and quality

| ID | Source | Label | Licence | Used for |
|---|---|---|---|---|
| E42 | FastAPI documentation | published | MIT | API framework |
| E43 | SQLite WAL documentation | published | public domain | storage behaviour |
| E50 | ONNX Runtime | repository-reported | MIT | serving runtime |
| E52 | OpenVINO | repository-reported | Apache-2.0 | alternative CPU runtime |
| E53 | Flask | repository-reported | BSD-3-Clause | comparison |
| E54 | Django | repository-reported | BSD-3-Clause | comparison |
| E55 | PostgreSQL | repository-reported | PostgreSQL licence | comparison |

## 5. Results

### 5.1 Backend

| Criterion | FastAPI | Flask | Django |
|---|---|---|---|
| Request/response validation | typed via Pydantic, from annotations | manual or extension | forms/serialisers |
| OpenAPI documentation | generated from the code | extension | extension |
| Admin UI for catalogue data | none | none | built in |
| Async support | native | limited | partial |
| Weight of the framework | small | small | large |
| Licence | MIT | BSD-3-Clause | BSD-3-Clause |

The workload is a handful of endpoints around an image pipeline: upload, analyse,
list products, list observations, read a shelf layout, list alerts. FastAPI's
validation and generated OpenAPI remove hand-written schema code for exactly that
shape, and its MIT licence imposes nothing. Django's admin is genuinely attractive
for editing a product catalogue, but it brings a full ORM, migrations, templates and
settings module for one CRUD surface — more to learn and more to break for a project
of this size.

**Chosen: FastAPI**, with the caveat that the decision is cheap to reverse because
the pipeline in R15 is framework-independent.

### 5.2 Database

| Criterion | SQLite | PostgreSQL |
|---|---|---|
| Setup | a file | a server, users, backups |
| Concurrency | one writer; readers concurrent under WAL | many writers |
| Network access | not over a network filesystem under WAL | native |
| Backup | copy the file (with care) | pg_dump |
| Fit here | single store, low write rate | multi-store, many concurrent writers |

SQLite in WAL mode gives concurrent readers with one writer, which matches an
application where analysis writes an observation per upload and the dashboard reads
history. The documented constraint matters: WAL requires all processes to be on the
same host, so it does not work over a network filesystem.

**Chosen: SQLite for the single-store product, with the schema written so that a
move to PostgreSQL is a connection-string change plus migrations.** Multi-store is
future scope in CORE.md; that is the point at which PostgreSQL earns its cost.

### 5.3 Inference runtime (measured)

Same `yolox_s.onnx`, same 640 px input, same 4 vCPU machine, 15 timed runs after 3
warm-up runs:

| Runtime | p50 | p95 | Relative |
|---|---|---|---|
| ONNX Runtime | 136.8 ms | 141.6 ms | 1.00× |
| OpenVINO | 73.3 ms | 73.8 ms | **1.87× faster** |

The outputs are the same graph evaluated numerically: mean absolute difference
0.001 and 99.9th-percentile difference 0.067, against a maximum output magnitude of
3.745. Detection-level equivalence was *not* demonstrated, because the COCO weights
return no detections on shelf imagery (R14), so there was nothing to compare.

Two honest caveats. The ONNX Runtime p50 here (136.8 ms) is slower than the 85 ms
measured in R14 on a different machine, which is the same run-to-run variability R14
already recorded — quote the ratio, not the absolute. And a 1.87× speed-up on a
73 ms operation does not change what the product can do: it makes a 20-frame upload
about 1.3 s faster.

**Chosen: ONNX Runtime as the default** (one runtime, x86 and ARM, simplest
deployment) **with OpenVINO as an optional x86 accelerator** behind a configuration
flag. Reversing this costs a dependency, not a rewrite.

### 5.4 GPU

Not required. Inference on CPU is tens of milliseconds per frame at 640 px, and the
product analyses a bounded number of frames per upload. A GPU would only matter for
training (R13, Kaggle) or for live multi-camera analysis, which is out of scope.

### 5.5 Frontend

The dashboard needs: upload, a product list, a shelf layout editor, an observation
history with overlays, and an alerts list. Two viable shapes:

| Option | Cost | Risk |
|---|---|---|
| Server-rendered pages plus small JavaScript modules | low | hand-written interactivity |
| React (or similar) single-page app plus the API | medium | build toolchain, two deployments |

**Chosen: server-rendered pages with small JavaScript modules for the first
version.** It keeps one deployable unit and one origin (no CORS), and the browser
camera path in R17 needs only `getUserMedia` and `MediaRecorder`. A framework can be
added later if the UI grows; it is not needed to satisfy CORE.md.

### 5.6 Architecture

```
                    ┌──────────────────────────────────────────┐
  browser           │  FastAPI application                     │
  ┌─────────┐       │  ┌────────────────┐  ┌────────────────┐  │
  │ upload  │──────▶│  │ upload endpoint│─▶│ job queue      │  │
  │ review  │◀──────│  │ read endpoints │  │ (in-process)   │  │
  │ alerts  │       │  └────────────────┘  └───────┬────────┘  │
  └─────────┘       │                              ▼           │
                    │  ┌──────────────────────────────────────┐│
                    │  │ analysis worker                      ││
                    │  │ decode → sample → detect → count →   ││
                    │  │ slots → merge → persist observation  ││
                    │  └───────┬──────────────────┬───────────┘│
                    └──────────┼──────────────────┼────────────┘
                               ▼                  ▼
                     ┌──────────────────┐  ┌──────────────────┐
                     │ ONNX Runtime     │  │ SQLite (WAL)     │
                     │ + model weights  │  │ catalogue,       │
                     │ (Apache-2.0)     │  │ planogram, obs,  │
                     └──────────────────┘  │ alerts, media    │
                                           └──────────────────┘
```

Data flow for one upload: image or video → sampled frames → detections → counting
and slot states → one observation row plus overlays → alert rules → dashboard.

The queue is in-process for the single-store product. It becomes a real queue
(Celery, RQ or similar) only when uploads must outlive a restart or when more than
one worker runs — neither is true today.

### 5.7 Hosting options

| Option | Cost (illustrative) | Privacy | Complexity |
|---|---|---|---|
| Local only (laptop or lab PC) | hardware already owned | full | lowest |
| Single small VPS | about $5–20 per month | footage leaves the store | low |
| On-premises store server | about $300–600 one-off for a mini PC | full | medium (store IT) |
| Local inference plus hosted dashboard | VPS plus store hardware | partial | high |

Prices are list prices seen at the time of writing, not quotes, and they exclude
annotation effort and staff time. The decisive constraint is not money: it is that
store footage is sensitive, so an on-premises or local option must remain available
even if a VPS is used for development.

**Chosen: a single deployable unit that runs locally or on one VPS**, with no
managed services, so that moving between the two is a copy and a restart.

## 6. Limitations

- No load test: concurrency claims are reasoned from documentation, not measured.
- No PostgreSQL benchmark; the recommendation is about setup cost, not throughput.
- Cost figures are illustrative list prices on the access date, not quotes.
- The runtime comparison used one model, one input size and one machine class.
- Frontend choice was not prototyped; the argument is about deployment surface.

## 7. Decision

- **D15 — FastAPI, SQLite (WAL), server-rendered frontend, single deployable unit.**
  The pipeline stays framework-independent so the choice can be revisited.
- **D16 — ONNX Runtime by default; OpenVINO optional on x86** (measured 1.87× on the
  same graph). No GPU for inference.
- **D17 — host locally or on one small VPS; no managed services.** Store footage
  stays where the owner puts it.

## 8. Remaining questions

1. Is a CPU-only deployment acceptable, or is GPU hardware assumed? (owner, Q06)
2. Is the dashboard distributed to a retailer? This changes the licence exposure.
   (owner, Q05)
3. Does the deployment need to run offline in a store with no internet? (owner)

## 9. Sources

- E42 FastAPI, https://fastapi.tiangolo.com/ — accessed 2026-12-29.
- E43 SQLite WAL, https://www.sqlite.org/wal.html — accessed 2026-12-29.
- E50 ONNX Runtime, https://github.com/microsoft/onnxruntime — MIT.
- E52 OpenVINO, https://github.com/openvinotoolkit/openvino — Apache-2.0.
- E53 Flask, https://github.com/pallets/flask — BSD-3-Clause.
- E54 Django, https://github.com/django/django — BSD-3-Clause.
- E55 PostgreSQL, https://github.com/postgres/postgres — PostgreSQL licence.

## 10. Reproducibility

```bash
curl -sSL -o .cache/yolox_s.onnx \
  https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_s.onnx
sha256sum .cache/yolox_s.onnx   # c5c2d13e…9063
pip install openvino
python3 benchmarks/run_runtime_comparison.py --out artifacts/runtime-comparison
```

Artifact: `artifacts/runtime-comparison/results.json`. Experiment row: X07-RUNTIMES.

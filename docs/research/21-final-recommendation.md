# R21 — Final technical recommendation

**Status:** complete
**Date:** 2026-12-29
**Work package:** R21
**Track:** A synthesis, with Track B gaps stated
**Depends on:** R16, R17, R18, R19, R20
**Related:** [decisions.md](decisions.md) D12–D18, [12-synthesis.md](12-synthesis.md)

## 1. Question

Given everything measured, what should ShelfSense be built from, and is it ready to
be built?

The ten questions below are the ones the brief asks to be answered explicitly. Each
answer cites evidence or is labelled a hypothesis. Where the answer depends on a
store, it says so instead of guessing.

## 2. Prior work and repository context

This study synthesises R16–R20. It does not add measurements. Where it repeats a
number, the number comes from the study named beside it.

## 3. Search method

Synthesis only. The underlying searches and runs are recorded in
[search-log.csv](search-log.csv) and [experiments.csv](experiments.csv).

## 4. Evidence and quality

| Claim type | Where it comes from |
|---|---|
| Measured by ShelfSense | R16, R17, R19, R20 (CI run 52513766037 and local runs) |
| Published | model and dataset cards, standards documents |
| Vendor-reported | commercial product claims in R18 |
| Hypothesis | anything about a retailer's own shelves |

## 5. Results

### Q1. Can ShelfSense use an already-trained retail AI model?

**Partly — for detection, not for counting, and not without fine-tuning.**

A licence-clean retail-trained detector exists (DETR-R50 on SKU-110K, Apache-2.0) and
it works on the kind of shelves it was trained on: mAP50 0.880, recall 0.920 (R16
§5.2). On a different retailer's shelves the same weights return 6.4× too many boxes
(R16 §5.2). So the answer is "yes as a starting point, no as a finished component".

### Q2. Which exact model and downloadable weights should we use?

**Primary:** `is36e/detr-resnet-50-sku110k` — DETR-R50 with 400 queries, 167 MB
safetensors, Apache-2.0, at
`https://huggingface.co/is36e/detr-resnet-50-sku110k`. It loads with `transformers`
alone, exports to ONNX, and is already retail-trained, so fine-tuning starts from a
shelf-aware backbone.

**Second candidate:** `benjamintli/dfine-xl_sku110k` (Apache-2.0), which is likely
more accurate but needs the D-FINE codebase. Choose between them after the first
fine-tune's error analysis.

**Not chosen:** Grounding DINO / OWLv2 / Florence-2 (zero-shot fails on dense
shelves), YOLO-World and `the-ones-ai/shelfsense` (AGPL), `foduucom` (no licence).

### Q3. Is custom training or fine-tuning necessary?

**Fine-tuning: yes. Training from scratch: no.**

Zero-shot recall was 0.00–0.03 on real shelves (R16 §5.3), which removes the
no-training option. In-domain accuracy of 0.88 with 0.92 recall (R16 §5.2) removes
the need to train from scratch. What is required is fine-tuning on shelves that look
like the target store's.

### Q4. How will uploads, recorded video and future CCTV work?

- **Images and video files:** uploaded through the API. A video is decoded, sampled
  at a fixed interval, analysed frame by frame, and merged into tracks so a product
  seen five times is counted once (R17 §5.3, measured: naive summing inflates counts
  1.6×–10.7×, merging lands within 10% at the right sampling rate).
- **Browser webcam:** optional demonstration capture through `getUserMedia` and
  `MediaRecorder`; needs HTTPS (R17 §5.1).
- **CCTV later:** the same code path accepts an RTSP URL, and ONVIF is the discovery
  interface retailers already have. This is deliberately *not* enabled, because live
  monitoring is future scope in CORE.md (D12).

### Q5. Recommended frontend, backend, database and inference stack?

| Layer | Choice | Why |
|---|---|---|
| Frontend | server-rendered pages plus small JavaScript modules | one deployable unit, no build toolchain, no CORS (R19 §5.5) |
| Backend | FastAPI | typed validation and generated OpenAPI for a small API (R19 §5.1) |
| Database | SQLite in WAL mode | concurrent readers, one writer, a file to back up; PostgreSQL when multi-store arrives (R19 §5.2) |
| Inference | ONNX Runtime, with OpenVINO optional on x86 | one portable runtime by default; measured 1.87× speed-up if wanted (R19 §5.3) |
| Queue | in-process for now | uploads are short and single-worker (R19 §5.6) |

### Q6. Where should AI processing and application hosting occur?

**On the same host as the application — locally, on one small VPS, or on-premises in
a store.** No GPU and no managed services are needed (R19 §5.4, §5.7). Store footage
is sensitive, so the on-premises option must stay available even if development
happens on a VPS.

### Q7. What existing components can be reused?

| Reuse | Component | Licence |
|---|---|---|
| Detector starting point | DETR-R50 SKU-110K weights | Apache-2.0 |
| Training data (if the owner has none) | SKUs on shelves PL | CC-BY-4.0 |
| Evaluation data | DattoResearch dense sample | CC-BY-4.0 |
| Inference | ONNX Runtime (or OpenVINO) | MIT / Apache-2.0 |
| Image and video I/O | OpenCV | Apache-2.0 |
| API | FastAPI | MIT |
| Annotation tool | Label Studio | Apache-2.0 |
| Dataset curation | FiftyOne | Apache-2.0 |
| Drawing | Supervision (optional) | MIT |

Explicitly not reused: any AGPL shelf project, any unlicensed repository, any model
whose training data is undisclosed.

### Q8. What must ShelfSense develop itself?

1. The product catalogue and the mapping from detections to products.
2. The shelf layout (planogram) model and the slot state machine.
3. Visible-versus-actual stock separation, including the freeze-on-blocked-view rule.
4. Observation history, alert rules and their false-alarm budget.
5. The dashboard and its vocabulary.
6. The fine-tuned model and its evaluation harness (the harness already exists).

Items 1–5 are application code, not research; item 6 is one training run once data
exists.

### Q9. Expected operating costs and hardware requirements?

| Item | Requirement | Cost (illustrative) |
|---|---|---|
| Inference hardware | 4 vCPU, no GPU; 1.0–1.4 s per image at 1024 px | included below |
| Hosting | one small VPS | about $5–20 per month |
| Store deployment | mini PC or existing store server | about $300–600 one-off |
| Training | Kaggle GPU (free tier) or equivalent | $0–20 per run |
| Storage | sampled frames and overlays only; 900 MB per hour of 2 Mbit/s video if raw were kept | dominated by retention policy |

The costs that matter are not compute: they are annotation hours and staff time, which
this research cannot price without a store.

### Q10. Are we ready to begin application development?

**Yes, for the application. Not yet for the accuracy claim.**

Ready: the stack is chosen and justified, the contracts exist and are tested, the
model path is proven end to end, and the licence chain is clear.

Not ready, and honestly blocked:

1. the fine-tuned model needs either store images or a decision to train on the
   CC-BY-4.0 Polish pack (K20);
2. the name needs a check, because an existing model family is also called ShelfSense
   (K17);
3. the licence texts need a reading before anything is distributed (Q05);
4. no accuracy number may be quoted for a retailer's shelves until Track B runs.

### What would change this recommendation

- If fine-tuning on the CC-BY-4.0 pack reaches a useful count error, the store-data
  dependency disappears and Track B becomes validation rather than a prerequisite.
- If the owner requires live camera monitoring in the first release, the scope change
  needs owner approval and R17's RTSP path becomes in-scope work.
- If the dashboard is distributed to a retailer, the licence review must include the
  AGPL question properly rather than as a footnote.
- If D-FINE fine-tunes materially better than DETR, the model choice changes and the
  rest of the stack does not.

## 6. Limitations

- Every accuracy statement is about public data, not the owner's shelves.
- Cost figures are illustrative list prices, not quotes.
- The recommendation assumes a single store and a small number of uploads per day.
- No component was load-tested.

## 7. Decision

Adopt D12–D18 as the implementation baseline: uploads plus optional webcam (D12),
sampled-and-merged video (D13), reuse components and build the application (D14),
FastAPI/SQLite/server-rendered (D15), ONNX Runtime with optional OpenVINO (D16),
local or single-VPS hosting (D17), and fine-tune a retail-trained Apache-2.0 detector
rather than shipping a foreign model or relying on zero-shot (D18).

## 8. Remaining questions

1. Store imagery, or train on the CC-BY-4.0 pack? (owner)
2. Is the name clear to use? (owner)
3. Is the dashboard distributed, and what does the licence review say? (owner, Q05)
4. What count error is acceptable for the demonstration? (owner)

## 9. Sources

See R16 §9, R17 §9, R18 §9 and R19 §9. This study adds no new sources; it cites the
evidence rows E27–E57 through those studies.

## 10. Reproducibility

No new runs. The commands for every quoted number are in the reproducibility section
of the study that produced it.

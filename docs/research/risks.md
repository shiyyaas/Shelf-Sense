# Research risk register

Likelihood and impact are low / medium / high. Every risk has an owner and a trigger that would confirm it. Reviewed at each sprint.

| ID | Risk | Likelihood | Impact | Trigger observed | Mitigation | Owner |
|---|---|---|---|---|---|---|
| K01 | No store grants permission, so Track B never starts | medium | high | No store contact after the first sprint | Track A proceeds alone; deliverable becomes a labelled public-data prototype plus this blocker record. Do not downgrade real-store claims. | repository owner |
| K02 | Dataset licences forbid commercial use | **high (confirmed for SKU-110K and RPC)** | high | Already observed | Train only labelled prototypes on non-commercial data; plan retailer-SKU data collection before any shipped model. | repository owner |
| K03 | Detector framework licence (AGPL/GPL) blocks a closed dashboard | **high (confirmed)** | high | Already observed | Apache-2.0 shortlist in D05; owner decision Q05. | repository owner |
| K04 | No GPU runner, so training cannot run remotely | high | medium | D03 blocked | CPU inference benchmarks meanwhile; owner chooses runner or service. | repository owner |
| K05 | Annotation capacity lower than the 300–500 image plan | medium | medium | Annotations per hour measured below plan | Shrink to 2–3 bays, fewer SKUs, and report the reduced power explicitly (§7.1). | repository owner |
| K06 | Gap detection precision too low for a stock statement | **high (published evidence: 27%)** | high | Slot F1 below target | Slot-based planogram truth; report as triage signal until slot F1 is met; restrict to plain shelves first. | R06 owner |
| K07 | Near-identical packaging confuses SKU identity | medium | medium | Confusion matrix shows variant pairs | Add a reject/unknown class and require manual verification; test with similar-looking variants in R05. | R04/R05 owner |
| K08 | Stale product reference data (packaging changed) | medium | medium | Reference images older than the packaging on shelf | Version reference images per packaging; flag stale references as unknown rather than mislabelled. | R08 owner |
| K09 | Visible counts mistaken for inventory by users | medium | high | Dashboard or alerts use the word stock without qualification | Keep the visible/actual split adopted in 01-existing-solutions.md §7; label every number with its source and observation time. | R09 owner |
| K10 | Video clips double count products across frames | medium | medium | Reported count changes when a clip is re-uploaded | Snapshot semantics, frame coverage and duplicate-suppression metrics (§6.2). | R05 owner |
| K11 | Sensitive retailer imagery committed or logged | low | high | Image or face in a commit, artifact or log | Only aggregate results and approved non-identifiable examples; the CI check blocks binary media in `docs/research/`. | repository owner |
| K12 | Research artifacts drift from the protocol (missing evidence rows) | medium | medium | CI check failure | `research-checks.yml` validates CSV schemas and study links on every push. | repository owner |
| K13 | Synthetic validation mistaken for real-shelf evidence | medium | high | A synthetic number quoted without its label | Every result carries `data_source: synthetic`; R14 states it in each table; a synthetic figure may never appear in a pilot claim. | R14 owner |
| K14 | Visibility-gate thresholds refuse readable store photos | medium | medium | False refusals appear on the first store capture | 0 false refusals on 15 clean synthetic frames today; re-tune on real captures and record the change in `experiments.csv`. | R07 owner |
| K15 | Training never runs because Kaggle credentials are not supplied | high | high | No `experiments.csv` row with status `completed` after the first sprint | Treat as a named blocker in every report; keep the CPU path measured and the fine-tuning question explicitly open. | repository owner |

# Research record schemas

Column definitions for the research CSVs and the manifest schema for datasets and planograms. `scripts/check_research_docs.py` validates all of these on every push, so a malformed row fails CI instead of silently rotting in the repository.

## evidence.csv

One row per included source. Header order is fixed.

| Column | Meaning |
|---|---|
| `id` | Stable identifier, `E01`, `E02`, … Referenced by studies. |
| `source_type` | `repo`, `dataset`, `paper`, `framework`, `vendor-doc`, `standard`. |
| `title` | Human title. |
| `url` | Canonical URL, no tracking parameters. |
| `version_or_commit` | Commit SHA, release tag or arXiv id. Empty only if the source has no version. |
| `accessed` | `YYYY-MM-DD`. |
| `evidence_label` | One of `published`, `repository-reported`, `independently-reproduced`, `shelfsense-measured`, `hypothesis`, `unknown`. |
| `question` | Work package the source informs. |
| `method` | One sentence. |
| `feature_coverage` | What the source does that matters to ShelfSense. |
| `data_and_classes` | Dataset, class count, split, size. |
| `hardware_software` | Hardware and software versions when performance is claimed. |
| `metrics_reported` | Exact metric names and values, with units. |
| `limitations` | What the source itself does not cover. |
| `license_status` | Verified terms, or `unclear` with the reason. |
| `score_problem_match` … `score_license_clarity` | Six quality scores, each 0, 1 or 2. |
| `reviewer_notes` | Why the source is or is not reusable. |

## search-log.csv

One row per query per source: `date`, `study`, `source`, `query`, `results_returned`, `screened`, `excluded`, `included`, `exclusion_reasons`, `notes`. Every `study` value must match a study file.

## experiments.csv

One row per experiment attempt, including failed and blocked ones: `experiment_id`, `study`, `question`, `status`, `dataset`, `dataset_version`, `split`, `model`, `model_version`, `environment`, `hardware`, `seed`, `config_summary`, `metrics`, `primary_result`, `result_units`, `artifacts`, `limitations`, `date`.

`status` is one of `planned`, `running`, `complete`, `failed`, `blocked`. A failed or blocked row keeps its conditions and the reason, so the same dead end is not re-explored.

## dataset manifest

`schemas/manifest.schema.json` describes the JSON manifest that accompanies any dataset used in an experiment, including store captures. The manifest, not the images, is committed:

```json
{
  "dataset_id": "sku110k",
  "origin": "public",
  "source_url": "https://github.com/eg4000/SKU110K_CVPR19",
  "version": "master@2023-03-24",
  "license": "academic, non-commercial only",
  "commercial_use": false,
  "classes": ["object"],
  "class_count": 1,
  "images": 11762,
  "splits": {"train": 8219, "val": 588, "test": 2935},
  "annotation_format": "csv bounding boxes",
  "checksums": {"sha256": "…"},
  "capture_conditions": {"lighting": "store", "angle": "handheld", "occlusion": "dense"},
  "sharing": "aggregate results only"
}
```

## planogram manifest

`schemas/planogram.schema.json` describes the expected shelf layout that slot truth is evaluated against. It is the reference for empty-slot and misplaced-product scoring, so it carries an explicit `slots` list with expected SKU and capacity rather than implicit geometry.

```json
{
  "planogram_id": "store-a-bay-03-v1",
  "store_id": "store-a",
  "bay_id": "A12-03",
  "valid_from": "2026-12-29",
  "rows": [
    {
      "row_id": "r1",
      "slots": [
        {"slot_id": "r1-s1", "expected_sku": "sku-001", "capacity_facings": 4, "polygon": [[0.10, 0.20], [0.35, 0.20], [0.35, 0.34], [0.10, 0.34]]}
      ]
    }
  ]
}
```

Polygons are normalised to the image frame, `[x, y]` pairs in reading order, so a planogram stays valid when the capture resolution changes.

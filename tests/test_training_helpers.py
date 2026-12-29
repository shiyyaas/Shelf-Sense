"""Helpers behind the remote training workflow (the run itself needs Kaggle credentials)."""

import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "training" / "kaggle"))

import train as kaggle_train  # noqa: E402


def test_exp_source_carries_dataset_shape():
    source = kaggle_train.build_exp_source(
        exp_name="yolox_s_shelf", data_dir="/kaggle/input/ds", num_classes=7,
        epochs=25, img_size=512, seed=3, model="yolox-s",
    )
    assert "self.num_classes = 7" in source
    assert "self.max_epoch = 25" in source
    assert "self.input_size = (512, 512)" in source
    assert 'self.data_dir = "/kaggle/input/ds"' in source
    assert "self.seed = 3" in source


def test_eval_parser_reads_both_ap_lines():
    text = (
        " Average Precision  (AP) @[ IoU=0.50:0.95 | area=   all | maxDets=100 ] = 0.416\n"
        " Average Precision  (AP) @[ IoU=0.50      | area=   all | maxDets=100 ] = 0.589\n"
    )
    metrics = kaggle_train.parse_eval_output(text)
    assert metrics == {"mAP50_95": 0.416, "mAP50": 0.589}


def test_eval_parser_returns_empty_when_metrics_absent():
    assert kaggle_train.parse_eval_output("no metrics here") == {}


def test_experiment_csv_gets_one_header_and_all_rows(tmp_path):
    path = tmp_path / "experiments.csv"
    row = {column: "value" for column in kaggle_train.EXPERIMENT_COLUMNS}
    row["experiment_id"] = "X-1"
    kaggle_train.append_experiment(path, row)
    row["experiment_id"] = "X-2"
    kaggle_train.append_experiment(path, row)
    rows = list(csv.DictReader(path.open()))
    assert [r["experiment_id"] for r in rows] == ["X-1", "X-2"]
    assert list(rows[0].keys()) == kaggle_train.EXPERIMENT_COLUMNS


def test_incomplete_experiment_row_is_refused(tmp_path):
    with pytest.raises(ValueError, match="missing columns"):
        kaggle_train.append_experiment(tmp_path / "e.csv", {"experiment_id": "X-1"})

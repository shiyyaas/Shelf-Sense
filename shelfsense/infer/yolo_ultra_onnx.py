"""YOLO11 retail detector, run from its published ONNX export.

Two checkpoints (nano and small) were fine-tuned on SKU-110K by `chistopat` and
published with ONNX exports, a `checksums.sha256` file and a `metrics.json`. Running
the ONNX export instead of the `.pt` keeps the Ultralytics runtime out of this
repository: the graph executes under ONNX Runtime, which is what a deployment would
use anyway.

The model emits one class (`object`) on a fixed 640x640 input, so it answers "how
many facings", never "which product". Its training data is SKU-110K, which is
research-only, so the checkpoint is a research artefact and not a shippable one.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from shelfsense.infer.base import Detection
from shelfsense.infer.yolox_onnx import letterbox

HF_REPO = "chistopat/sku110k-yolo11-object-detector"
PUBLISHED_SHA256 = {
    "sku110k-yolo11-n640.onnx": "5810269bf9687ca93b0d4e1bc91cb83ac4311cd48d91c4f6091777721ba083c5",
    "sku110k-yolo11-s640.onnx": "e8bc019d4241cf9486c4b6aaf50d51b652b3a0d641fce1189fbba12136794cd1",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_url(filename: str) -> str:
    return f"https://huggingface.co/{HF_REPO}/resolve/main/weights/{filename}"


class Yolo11Sku110kDetector:
    """Ultralytics YOLO11 export, one class, 640x640, decoded here rather than by Ultralytics."""

    trains_on = "SKU-110K (research-only dataset)"
    classes = ("object",)
    licence = "model card: 'other'; derived from SKU-110K, so research use only (see R22)"
    weights_url = f"https://huggingface.co/{HF_REPO}"

    def __init__(self, weights: Path | str, variant: str = "n", score_threshold: float = 0.3,
                 iou_threshold: float = 0.5, max_detections: int = 300, threads: int = 4,
                 verify_hash: bool = True):
        import onnxruntime as ort

        self.path = Path(weights)
        self.name = f"yolo11{variant}-sku110k-640"
        self.variant = variant
        self.score_threshold = score_threshold
        self.iou_threshold = iou_threshold
        self.max_detections = max_detections
        self.expected_sha256 = PUBLISHED_SHA256.get(self.path.name)
        self.sha256 = sha256_file(self.path)
        if verify_hash and self.expected_sha256 and self.sha256 != self.expected_sha256:
            raise ValueError(
                f"{self.path.name}: sha256 {self.sha256[:12]}… does not match the published "
                f"{self.expected_sha256[:12]}…"
            )
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        self.session = ort.InferenceSession(str(self.path), sess_options=options,
                                            providers=["CPUExecutionProvider"])
        self.input_name = self.session.get_inputs()[0].name
        shape = self.session.get_inputs()[0].shape
        self.input_size = int(shape[2]) if isinstance(shape[2], int) else 640

    def predict(self, image: np.ndarray) -> list[Detection]:
        padded, ratio, pad_x, pad_y = letterbox(image, self.input_size)
        tensor = np.transpose(padded.astype(np.float32) / 255.0, (2, 0, 1))[None, ...]
        raw = self.session.run(None, {self.input_name: tensor})[0]
        # Export layout is [1, 4 + classes, anchors]; box is cx, cy, w, h in input pixels.
        prediction = np.asarray(raw)[0].T
        boxes_cxcywh = prediction[:, :4]
        scores = prediction[:, 4:].max(axis=1)
        keep = scores >= self.score_threshold
        if not keep.any():
            return []
        boxes = np.empty_like(boxes_cxcywh[keep])
        chosen = boxes_cxcywh[keep]
        boxes[:, 0] = chosen[:, 0] - chosen[:, 2] / 2.0
        boxes[:, 1] = chosen[:, 1] - chosen[:, 3] / 2.0
        boxes[:, 2] = chosen[:, 0] + chosen[:, 2] / 2.0
        boxes[:, 3] = chosen[:, 1] + chosen[:, 3] / 2.0
        boxes[:, [0, 2]] = (boxes[:, [0, 2]] - pad_x) / ratio
        boxes[:, [1, 3]] = (boxes[:, [1, 3]] - pad_y) / ratio
        scores = scores[keep]

        order = np.argsort(-scores)
        kept: list[int] = []
        while order.size > 0 and len(kept) < self.max_detections:
            best = int(order[0])
            kept.append(best)
            rest = order[1:]
            if rest.size == 0:
                break
            order = rest[self._iou(boxes[best], boxes[rest]) <= self.iou_threshold]
        height, width = image.shape[:2]
        detections = []
        for index in kept:
            x0, y0, x1, y1 = boxes[index]
            detections.append(Detection(
                (float(np.clip(x0, 0, width)), float(np.clip(y0, 0, height)),
                 float(np.clip(x1, 0, width)), float(np.clip(y1, 0, height))),
                float(scores[index]), "product"))
        return detections

    @staticmethod
    def _iou(box: np.ndarray, others: np.ndarray) -> np.ndarray:
        x1 = np.maximum(box[0], others[:, 0])
        y1 = np.maximum(box[1], others[:, 1])
        x2 = np.minimum(box[2], others[:, 2])
        y2 = np.minimum(box[3], others[:, 3])
        inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
        area_box = (box[2] - box[0]) * (box[3] - box[1])
        area_others = (others[:, 2] - others[:, 0]) * (others[:, 3] - others[:, 1])
        union = area_box + area_others - inter
        return np.where(union > 0, inter / np.maximum(union, 1e-9), 0.0)

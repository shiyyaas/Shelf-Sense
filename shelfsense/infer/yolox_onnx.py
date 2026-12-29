"""YOLOX ONNX adapter (Apache-2.0 framework and weights).

The released export in the YOLOX 0.1.1rc0 release ships raw head outputs, so
decoding happens here: (offset + grid) * stride for centres and exp(wh) * stride
for sizes. Verified against the shipped files: yolox_tiny.onnx is 416 px with
3549 anchors, yolox_s.onnx is 640 px with 8400 anchors.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .base import Detection, DetectorInfo

COCO_CLASSES = (
    "person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck", "boat",
    "traffic light", "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat",
    "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe", "backpack",
    "umbrella", "handbag", "tie", "suitcase", "frisbee", "skis", "snowboard", "sports ball",
    "kite", "baseball bat", "baseball glove", "skateboard", "surfboard", "tennis racket",
    "bottle", "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple",
    "sandwich", "orange", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair",
    "couch", "potted plant", "bed", "dining table", "toilet", "tv", "laptop", "mouse",
    "remote", "keyboard", "cell phone", "microwave", "oven", "toaster", "sink",
    "refrigerator", "book", "clock", "vase", "scissors", "teddy bear", "hair drier",
    "toothbrush",
)
STRIDES = (8, 16, 32)
PAD_VALUE = 114.0


@dataclass(frozen=True)
class GridLayout:
    grids: np.ndarray  # (N, 2) cell coordinates, x then y
    strides: np.ndarray  # (N, 1)

    @property
    def count(self) -> int:
        return int(self.grids.shape[0])


def grid_layout(input_size: int, strides: tuple[int, ...] = STRIDES) -> GridLayout:
    grids, expanded = [], []
    for stride in strides:
        size = input_size // stride
        xv, yv = np.meshgrid(np.arange(size), np.arange(size))
        grids.append(np.stack((xv, yv), axis=2).reshape(1, -1, 2))
        expanded.append(np.full((size * size, 1), stride, dtype=np.float32))
    return GridLayout(
        grids=np.concatenate(grids, axis=1).astype(np.float32)[0],
        strides=np.concatenate(expanded, axis=0).astype(np.float32),
    )


def letterbox(image: np.ndarray, input_size: int, pad_value: float = PAD_VALUE) -> tuple[np.ndarray, float, float, float]:
    """Resize preserving aspect ratio, pad to a square. Returns image, ratio, pad_x, pad_y."""
    height, width = image.shape[:2]
    ratio = min(input_size / width, input_size / height)
    new_w, new_h = int(round(width * ratio)), int(round(height * ratio))
    from PIL import Image

    resized = np.asarray(Image.fromarray(image).resize((new_w, new_h), Image.BILINEAR), dtype=np.float32)
    canvas = np.full((input_size, input_size, 3), pad_value, dtype=np.float32)
    pad_x = (input_size - new_w) // 2
    pad_y = (input_size - new_h) // 2
    canvas[pad_y:pad_y + new_h, pad_x:pad_x + new_w] = resized
    return canvas, ratio, float(pad_x), float(pad_y)


def decode_raw(output: np.ndarray, layout: GridLayout) -> np.ndarray:
    """Decode raw YOLOX head output (N, 85) into xyxy boxes plus scores."""
    out = np.asarray(output, dtype=np.float32)
    if out.ndim == 3:
        out = out[0]
    if out.shape[0] != layout.count:
        raise ValueError(f"expected {layout.count} anchors, got {out.shape[0]}")
    centres = (out[:, :2] + layout.grids) * layout.strides
    sizes = np.exp(out[:, 2:4]) * layout.strides
    boxes = np.concatenate([centres - sizes / 2.0, centres + sizes / 2.0], axis=1)
    obj = out[:, 4]
    class_scores = out[:, 5:]
    labels = class_scores.argmax(axis=1)
    scores = obj * class_scores[np.arange(class_scores.shape[0]), labels]
    return np.concatenate([boxes, scores[:, None], labels[:, None].astype(np.float32)], axis=1)


def nms_per_class(boxes: np.ndarray, scores: np.ndarray, labels: np.ndarray, iou_threshold: float = 0.5) -> np.ndarray:
    """Greedy per-class NMS. Returns kept indices."""
    keep: list[int] = []
    for label in np.unique(labels):
        idx = np.where(labels == label)[0]
        order = idx[np.argsort(-scores[idx])]
        while order.size > 0:
            best = order[0]
            keep.append(int(best))
            if order.size == 1:
                break
            rest = order[1:]
            iou = _iou(boxes[best], boxes[rest])
            order = rest[iou <= iou_threshold]
    return np.array(sorted(keep), dtype=int)


def _iou(box: np.ndarray, others: np.ndarray) -> np.ndarray:
    x1 = np.maximum(box[0], others[:, 0])
    y1 = np.maximum(box[1], others[:, 1])
    x2 = np.minimum(box[2], others[:, 2])
    y2 = np.minimum(box[3], others[:, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    area = max(0.0, box[2] - box[0]) * max(0.0, box[3] - box[1])
    areas = np.clip(others[:, 2] - others[:, 0], 0, None) * np.clip(others[:, 3] - others[:, 1], 0, None)
    union = area + areas - inter
    return np.where(union > 0, inter / np.maximum(union, 1e-9), 0.0)


class YoloxOnnxDetector:
    def __init__(
        self,
        model_path: str | Path,
        input_size: int | None = None,
        score_threshold: float = 0.3,
        iou_threshold: float = 0.5,
        max_detections: int = 1000,
        classes: tuple[str, ...] = COCO_CLASSES,
        name: str | None = None,
    ) -> None:
        import onnxruntime as ort

        self.model_path = Path(model_path)
        self.session = ort.InferenceSession(str(self.model_path), providers=["CPUExecutionProvider"])
        self.input_name = self.session.get_inputs()[0].name
        shape = self.session.get_inputs()[0].shape
        self.input_size = int(input_size or shape[2])
        self.layout = grid_layout(self.input_size)
        self.score_threshold = score_threshold
        self.iou_threshold = iou_threshold
        self.max_detections = max_detections
        self.classes = classes
        self.info = DetectorInfo(
            name=name or f"yolox-onnx-{self.input_size}",
            version="0.1.1rc0",
            licence="Apache-2.0 (YOLOX code and released weights)",
            weights_origin="COCO pretrained, Megvii YOLOX release 0.1.1rc0",
            input_size=self.input_size,
            commercial_use=True,
            notes=(
                "COCO classes; no retail SKU classes",
                "not fine-tuned on shelf imagery",
                f"anchors={self.layout.count}",
            ),
        )

    def predict(self, image: np.ndarray) -> list[Detection]:
        canvas, ratio, pad_x, pad_y = letterbox(image, self.input_size)
        tensor = canvas.transpose(2, 0, 1)[None].astype(np.float32)
        raw = self.session.run(None, {self.input_name: tensor})[0]
        decoded = decode_raw(raw, self.layout)
        keep = decoded[:, 4] >= self.score_threshold
        decoded = decoded[keep]
        if decoded.size == 0:
            return []
        boxes, scores, labels = decoded[:, :4], decoded[:, 4], decoded[:, 5].astype(int)
        kept = nms_per_class(boxes, scores, labels, self.iou_threshold)[: self.max_detections]
        detections: list[Detection] = []
        for index in kept:
            x1, y1, x2, y2 = boxes[index]
            detections.append(
                Detection(
                    box=(
                        float((x1 - pad_x) / ratio),
                        float((y1 - pad_y) / ratio),
                        float((x2 - pad_x) / ratio),
                        float((y2 - pad_y) / ratio),
                    ),
                    score=float(scores[index]),
                    label=self.classes[int(labels[index])] if int(labels[index]) < len(self.classes) else str(int(labels[index])),
                )
            )
        return detections

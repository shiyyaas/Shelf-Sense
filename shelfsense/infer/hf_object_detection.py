"""Generic transformers object detector, used for the non-DETR transformer comparators.

YOLOS and D-FINE are DETR-family transformers with different backbones and heads. Both
load through `AutoModelForObjectDetection`, so one adapter covers them and keeps the
comparison honest: every model in R22 sees the same images, the same score threshold
and the same post-processing call, and only the architecture and weights differ.

Single-class retail checkpoints expose one product class; a background slot, where the
checkpoint has one, is dropped rather than counted as a product.
"""

from __future__ import annotations

import numpy as np

from shelfsense.infer.base import Detection
from shelfsense.infer.detr_hf import is_background_label


class HuggingFaceObjectDetector:
    def __init__(self, model_id: str, name: str, licence: str, trains_on: str,
                 min_score: float = 0.3, threads: int = 4, revision: str | None = None):
        import torch
        from transformers import AutoImageProcessor, AutoModelForObjectDetection

        torch.set_num_threads(threads)
        self.torch = torch
        self.model_id = model_id
        self.name = name
        self.licence = licence
        self.trains_on = trains_on
        self.weights_url = f"https://huggingface.co/{model_id}"
        self.min_score = min_score
        self.processor = AutoImageProcessor.from_pretrained(model_id, revision=revision)
        self.model = AutoModelForObjectDetection.from_pretrained(model_id, revision=revision).eval()
        # A single-class retail checkpoint labels its only class 0 and has no
        # background slot; filtering class 0 there would discard every detection.
        self._drop_background = len(self.model.config.id2label) > 1
        # Disclosed so that a latency or accuracy gap can be read against the
        # resolution each model actually ran at.
        size = getattr(self.processor, "size", {}) or {}
        self.input_size = {k: v for k, v in dict(size).items() if v is not None} or "native"
        self.max_detections = int(getattr(self.model.config, "num_queries", 300))

    def predict(self, image: np.ndarray) -> list[Detection]:
        from PIL import Image

        pil = Image.fromarray(image)
        inputs = self.processor(images=pil, return_tensors="pt")
        with self.torch.inference_mode():
            outputs = self.model(**inputs)
        results = self.processor.post_process_object_detection(
            outputs, target_sizes=self.torch.tensor([pil.size[::-1]]), threshold=self.min_score
        )[0]
        detections = []
        for score, label_id, box in zip(results["scores"], results["labels"], results["boxes"]):
            label = self.model.config.id2label.get(int(label_id), str(int(label_id)))
            if self._drop_background and is_background_label(label):
                continue
            x0, y0, x1, y1 = (float(v) for v in box)
            detections.append(Detection((x0, y0, x1, y1), float(score), "product"))
        return detections


def dfine_sku110k(min_score: float = 0.3, threads: int = 4) -> HuggingFaceObjectDetector:
    return HuggingFaceObjectDetector(
        model_id="benjamintli/dfine-xl_sku110k",
        name="dfine-xl-sku110k",
        licence="Apache-2.0 (model card); trained on SKU-110K",
        trains_on="SKU-110K, from an Objects365-pretrained D-FINE XL",
        min_score=min_score, threads=threads)


def yolos_tiny_sku110k(min_score: float = 0.3, threads: int = 4) -> HuggingFaceObjectDetector:
    return HuggingFaceObjectDetector(
        model_id="Bartek7630/yolos-tiny-sku110k-refined",
        name="yolos-tiny-sku110k",
        licence="none declared (research evaluation only)",
        trains_on="SKU-110K, refined from a YOLOS-tiny checkpoint",
        min_score=min_score, threads=threads)

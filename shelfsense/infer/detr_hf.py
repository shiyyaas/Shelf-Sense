"""DETR detector fine-tuned on SKU-110K (Apache-2.0 weights).

This is the only licence-clean *retail-trained* detector found on the Hub: DETR-R50
with 400 object queries, fine-tuned on SKU-110K, exporting a single "SKU Item" class.
It detects product instances, not SKUs, so it answers "how many facings" and not
"which product".
"""

from __future__ import annotations

import numpy as np

from shelfsense.infer.base import Detection

DEFAULT_MODEL = "is36e/detr-resnet-50-sku110k"
PROCESSOR_FALLBACK = "facebook/detr-resnet-50"


def is_background_label(label: str) -> bool:
    """DETR's class 0 is the background slot, not a product class."""
    return label.upper().startswith("LABEL_0") or label.lower() in {"n/a", "background"}


class DetrSku110kDetector:
    name = "detr-r50-sku110k"
    version = "is36e/detr-resnet-50-sku110k"
    licence = "Apache-2.0"
    weights_url = "https://huggingface.co/is36e/detr-resnet-50-sku110k"
    trains_on = "SKU-110K (research-only dataset); weights redistributed under Apache-2.0"

    def __init__(self, model_id: str = DEFAULT_MODEL, min_score: float = 0.3,
                 processor_id: str | None = None, threads: int = 4):
        import torch
        from transformers import DetrForObjectDetection, DetrImageProcessor

        torch.set_num_threads(threads)
        self.torch = torch
        self.min_score = min_score
        self.model_id = model_id
        try:
            self.processor = DetrImageProcessor.from_pretrained(model_id)
        except OSError:
            self.processor = DetrImageProcessor.from_pretrained(processor_id or PROCESSOR_FALLBACK)
        self.model = DetrForObjectDetection.from_pretrained(model_id).eval()
        size = getattr(self.processor, "size", {}) or {}
        self.input_size = {k: v for k, v in dict(size).items() if v is not None} or "native"
        self.max_detections = int(getattr(self.model.config, "num_queries", 300))

    def predict(self, image: np.ndarray) -> list[Detection]:
        from PIL import Image

        pil = Image.fromarray(image)
        inputs = self.processor(images=pil, return_tensors="pt")
        with self.torch.inference_mode():
            outputs = self.model(**inputs)
        target_sizes = self.torch.tensor([pil.size[::-1]])
        results = self.processor.post_process_object_detection(
            outputs, target_sizes=target_sizes, threshold=self.min_score
        )[0]
        detections = []
        for score, label_id, box in zip(results["scores"], results["labels"], results["boxes"]):
            label = self.model.config.id2label.get(int(label_id), str(int(label_id)))
            if is_background_label(label):
                continue
            x0, y0, x1, y1 = (float(v) for v in box)
            detections.append(Detection((x0, y0, x1, y1), float(score), "product"))
        return detections

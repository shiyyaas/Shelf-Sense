"""Open-vocabulary detector used as a no-training alternative.

Grounding DINO takes a text prompt, so it can be asked for "product" on any shelf
without fine-tuning. It is the cheapest way to test whether a general model is
enough; if it is not, that is evidence for fine-tuning rather than a guess.
"""

from __future__ import annotations

import numpy as np

from shelfsense.infer.base import Detection

DEFAULT_MODEL = "IDEA-Research/grounding-dino-tiny"


class GroundingDinoZeroShot:
    name = "grounding-dino-tiny"
    version = "IDEA-Research/grounding-dino-tiny"
    licence = "Apache-2.0"
    weights_url = "https://huggingface.co/IDEA-Research/grounding-dino-tiny"
    trains_on = "O365, GoldG, Cap4M, OpenImage, LAION-5B and more (see model card)"

    def __init__(self, model_id: str = DEFAULT_MODEL, prompt: str = "product.",
                 box_threshold: float = 0.3, text_threshold: float = 0.25, threads: int = 4):
        import torch
        from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor

        torch.set_num_threads(threads)
        self.torch = torch
        self.prompt = prompt
        self.box_threshold = box_threshold
        self.text_threshold = text_threshold
        self.processor = AutoProcessor.from_pretrained(model_id)
        self.model = AutoModelForZeroShotObjectDetection.from_pretrained(model_id).eval()

    def predict(self, image: np.ndarray) -> list[Detection]:
        from PIL import Image

        pil = Image.fromarray(image)
        inputs = self.processor(images=pil, text=self.prompt, return_tensors="pt")
        with self.torch.inference_mode():
            outputs = self.model(**inputs)
        kwargs = dict(text_threshold=self.text_threshold, target_sizes=[pil.size[::-1]])
        try:
            results = self.processor.post_process_grounded_object_detection(
                outputs, inputs["input_ids"], threshold=self.box_threshold, **kwargs)[0]
        except TypeError:  # transformers < 4.51 named this argument box_threshold
            results = self.processor.post_process_grounded_object_detection(
                outputs, inputs["input_ids"], box_threshold=self.box_threshold, **kwargs)[0]
        detections = []
        for score, box in zip(results["scores"], results["boxes"]):
            x0, y0, x1, y1 = (float(v) for v in box)
            detections.append(Detection((x0, y0, x1, y1), float(score), "product"))
        return detections

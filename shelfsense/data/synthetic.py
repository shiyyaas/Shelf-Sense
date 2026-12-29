"""Procedural shelf scenes with exact ground truth.

Purpose: exercise the counting and slot-state contracts end to end while no store
imagery exists. These images are rendered, not photographed, so every result from
them is labelled `synthetic` and can never stand in for real-store evidence
(PLAN 5.1, AGENTS.md). The generator is seeded so a run is reproducible, and the
planogram it emits uses the same schema as a real store layout.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BACKGROUND = (222, 222, 226)
SHELF_BOARD = (146, 146, 152)
BORDER = (28, 28, 30)
OCCLUDER = (52, 52, 58)


@dataclass(frozen=True)
class Sku:
    sku_id: str
    name: str
    rgb: tuple[int, int, int]


SKUS: tuple[Sku, ...] = (
    Sku("sku-cola", "Cola 330ml", (198, 38, 42)),
    Sku("sku-chips", "Chips 150g", (34, 72, 196)),
    Sku("sku-water", "Water 500ml", (32, 178, 190)),
    Sku("sku-juice", "Juice 1L", (232, 132, 20)),
    Sku("sku-mints", "Mints 40g", (36, 152, 92)),
)
PALETTE: dict[str, tuple[int, int, int]] = {s.sku_id: s.rgb for s in SKUS}


@dataclass
class SlotTruth:
    slot_id: str
    row_id: str
    expected_sku: str
    capacity: int
    state: str
    visible_counts: dict[str, int]
    polygon: tuple[tuple[float, float], ...]


@dataclass
class Scene:
    image: np.ndarray
    detections_truth: list[dict] = field(default_factory=list)
    slots: list[SlotTruth] = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    def truth_counts(self) -> dict[str, int]:
        totals: dict[str, int] = {}
        for slot in self.slots:
            if slot.state in ("obstructed", "not_assessable"):
                continue
            for sku, count in slot.visible_counts.items():
                totals[sku] = totals.get(sku, 0) + count
        return totals

    def slot_states(self) -> dict[str, str]:
        return {slot.slot_id: slot.state for slot in self.slots}

    def coco(self, image_id: int = 1) -> dict:
        ids = {s.sku_id: i + 1 for i, s in enumerate(SKUS)}
        annotations = []
        for index, det in enumerate(self.detections_truth, start=1):
            x1, y1, x2, y2 = det["box"]
            annotations.append(
                {
                    "id": index,
                    "image_id": image_id,
                    "category_id": ids[det["sku"]],
                    "bbox": [x1, y1, x2 - x1, y2 - y1],
                    "area": (x2 - x1) * (y2 - y1),
                    "iscrowd": 0,
                    "slot_id": det["slot_id"],
                }
            )
        return {
            "images": [{"id": image_id, "file_name": self.meta.get("file_name", "scene.jpg"),
                        "width": self.image.shape[1], "height": self.image.shape[0]}],
            "categories": [{"id": ids[s.sku_id], "name": s.sku_id} for s in SKUS],
            "annotations": annotations,
        }

    def planogram(self, planogram_id: str = "synthetic-bay", store_id: str = "synthetic",
                  bay_id: str = "SYN-01", valid_from: str = "2026-12-29") -> dict:
        rows: dict[str, list[dict]] = {}
        for slot in self.slots:
            rows.setdefault(slot.row_id, []).append(
                {
                    "slot_id": slot.slot_id,
                    "expected_sku": slot.expected_sku,
                    "capacity_facings": slot.capacity,
                    "polygon": [[round(x, 6), round(y, 6)] for x, y in slot.polygon],
                }
            )
        return {
            "planogram_id": planogram_id,
            "store_id": store_id,
            "bay_id": bay_id,
            "valid_from": valid_from,
            "rows": [{"row_id": rid, "slots": slots} for rid, slots in rows.items()],
        }


def _shade(rgb: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    return tuple(int(np.clip(c * factor, 0, 255)) for c in rgb)


def generate_scene(
    seed: int = 0,
    width: int = 1280,
    height: int = 720,
    rows: int = 3,
    slots_per_row: int = 6,
    capacity_range: tuple[int, int] = (2, 4),
    empty_prob: float = 0.12,
    low_prob: float = 0.15,
    misplace_prob: float = 0.10,
    occlude_prob: float = 0.06,
    glare: float = 0.0,
    blur_radius: float = 0.0,
    noise: float = 0.0,
    blocked: bool = False,
    include_unknown: bool = False,
) -> Scene:
    rng = np.random.default_rng(seed)
    canvas = np.zeros((height, width, 3), dtype=np.uint8)
    gradient = np.linspace(1.03, 0.93, height, dtype=np.float32)[:, None, None]
    canvas[:] = np.clip(np.array(BACKGROUND, dtype=np.float32) * gradient, 0, 255).astype(np.uint8)
    image = Image.fromarray(canvas)
    draw = ImageDraw.Draw(image)

    margin_x = int(width * 0.03)
    top = int(height * 0.06)
    usable_h = height - top * 2
    row_h = usable_h // rows
    shelf_px = max(3, height // 180)

    slots: list[SlotTruth] = []
    detections: list[dict] = []

    for row_index in range(rows):
        y0 = top + row_index * row_h
        board_y = y0 + row_h - shelf_px
        draw.rectangle([0, board_y, width, board_y + shelf_px], fill=SHELF_BOARD)
        cell_w = (width - 2 * margin_x) // slots_per_row
        for slot_index in range(slots_per_row):
            x0 = margin_x + slot_index * cell_w
            capacity = int(rng.integers(capacity_range[0], capacity_range[1] + 1))
            sku = SKUS[int(rng.integers(0, len(SKUS)))]
            slot_id = f"r{row_index + 1}-s{slot_index + 1}"
            row_id = f"r{row_index + 1}"

            state = _choose_state(rng, empty_prob, low_prob, misplace_prob)
            drawn_sku = sku
            facings = capacity
            if state == "empty":
                facings = 0
            elif state == "low":
                facings = int(rng.integers(1, capacity))
            elif state == "misplaced":
                others = [s for s in SKUS if s.sku_id != sku.sku_id]
                drawn_sku = others[int(rng.integers(0, len(others)))]
                facings = capacity
            obstructed = state == "obstructed" or (rng.random() < occlude_prob)
            if obstructed:
                state = "obstructed"

            indent = 4
            inner_w = cell_w - indent * 2
            facing_w = inner_w / max(capacity, 1)
            facing_h = int(row_h * 0.62)
            base_y = board_y - facing_h
            visible: dict[str, int] = {}
            for facing in range(facings):
                fx0 = x0 + indent + facing * facing_w + 2
                fx1 = x0 + indent + (facing + 1) * facing_w - 2
                jitter = float(rng.uniform(0.0, 2.0))
                fy0 = base_y - jitter
                fy1 = board_y - 1
                box = (fx0, fy0, fx1, fy1)
                label = drawn_sku.sku_id
                if include_unknown and rng.random() < 0.04:
                    label = "unknown-product"
                    fill = (170, 30, 150)
                else:
                    fill = drawn_sku.rgb
                draw.rectangle(box, fill=fill, outline=BORDER, width=2)
                band_h = max(3, int((fy1 - fy0) * 0.22))
                shade = _shade(fill, 1.55)
                draw.rectangle([fx0 + 3, fy0 + 0.25 * (fy1 - fy0), fx1 - 3, fy0 + 0.25 * (fy1 - fy0) + band_h],
                               fill=shade)
                detections.append({"sku": label, "slot_id": slot_id,
                                   "box": (float(fx0), float(fy0), float(fx1), float(fy1))})
                if state != "obstructed":
                    visible[label] = visible.get(label, 0) + 1

            if state == "obstructed":
                draw.rectangle([x0 + 2, base_y - 6, x0 + cell_w - 2, board_y + shelf_px // 2], fill=OCCLUDER)

            polygon = (
                (x0 / width, y0 / height),
                ((x0 + cell_w) / width, y0 / height),
                ((x0 + cell_w) / width, board_y / height),
                (x0 / width, board_y / height),
            )
            slots.append(
                SlotTruth(
                    slot_id=slot_id,
                    row_id=row_id,
                    expected_sku=sku.sku_id,
                    capacity=capacity,
                    state=state,
                    visible_counts=visible,
                    polygon=polygon,
                )
            )

    array = np.asarray(image, dtype=np.uint8).copy()

    if glare > 0:
        xs = np.linspace(0, 1, width, dtype=np.float32)[None, :]
        ys = np.linspace(0, 1, height, dtype=np.float32)[:, None]
        band = np.exp(-((xs - 0.65) ** 2) / 0.01) * np.exp(-((ys - 0.35) ** 2) / 0.25)
        array = np.clip(array.astype(np.float32) + glare * 255.0 * band[..., None], 0, 255).astype(np.uint8)

    if blur_radius > 0:
        array = np.asarray(Image.fromarray(array).filter(ImageFilter.GaussianBlur(blur_radius)), dtype=np.uint8)

    if noise > 0:
        array = np.clip(array.astype(np.float32) + rng.normal(0, noise * 255.0, array.shape), 0, 255).astype(np.uint8)

    if blocked:
        array = np.full_like(array, OCCLUDER[0])
        for slot in slots:
            slot.state = "not_assessable"
            slot.visible_counts = {}

    meta = {
        "seed": seed,
        "width": width,
        "height": height,
        "rows": rows,
        "slots_per_row": slots_per_row,
        "glare": glare,
        "blur_radius": blur_radius,
        "noise": noise,
        "blocked": blocked,
        "source": "synthetic",
        "note": "rendered scene, not store imagery",
    }
    return Scene(image=array, detections_truth=detections, slots=slots, meta=meta)


def _choose_state(rng: np.random.Generator, empty_prob: float, low_prob: float, misplace_prob: float) -> str:
    draw = rng.random()
    if draw < empty_prob:
        return "empty"
    if draw < empty_prob + low_prob:
        return "low"
    if draw < empty_prob + low_prob + misplace_prob:
        return "misplaced"
    return "occupied"


def save_scene(scene: Scene, out_dir: str | Path, stem: str = "scene") -> dict[str, Path]:
    """Write image, COCO annotations, planogram and truth to disk."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    image_path = out / f"{stem}.jpg"
    from PIL import Image as PILImage

    PILImage.fromarray(scene.image).save(image_path, quality=92)
    coco = scene.coco()
    coco["images"][0]["file_name"] = image_path.name
    paths = {
        "image": image_path,
        "coco": out / f"{stem}.coco.json",
        "planogram": out / f"{stem}.planogram.json",
        "truth": out / f"{stem}.truth.json",
    }
    paths["coco"].write_text(json.dumps(coco, indent=1), encoding="utf-8")
    paths["planogram"].write_text(json.dumps(scene.planogram(), indent=1), encoding="utf-8")
    paths["truth"].write_text(
        json.dumps({"slot_states": scene.slot_states(), "counts": scene.truth_counts(), "meta": scene.meta}, indent=1),
        encoding="utf-8",
    )
    return paths

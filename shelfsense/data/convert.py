"""COCO <-> YOLO conversion. Round-trip is asserted in the tests."""

from __future__ import annotations

import json
from pathlib import Path


def coco_to_yolo(coco: dict, out_dir: str | Path) -> dict[str, int]:
    """Write one normalised label file per image plus `classes.txt`.

    YOLO rows are `class cx cy w h`, all normalised to the image size.
    Returns a mapping of image id to number of boxes written.
    """
    out = Path(out_dir)
    labels_dir = out / "labels"
    labels_dir.mkdir(parents=True, exist_ok=True)
    images = {image["id"]: image for image in coco["images"]}
    classes = sorted(coco["categories"], key=lambda c: c["id"])
    class_index = {category["id"]: i for i, category in enumerate(classes)}
    (out / "classes.txt").write_text("\n".join(c["name"] for c in classes) + "\n", encoding="utf-8")

    grouped: dict[int, list[str]] = {image_id: [] for image_id in images}
    for annotation in coco["annotations"]:
        image = images[annotation["image_id"]]
        width, height = image["width"], image["height"]
        x, y, w, h = annotation["bbox"]
        cx, cy = (x + w / 2) / width, (y + h / 2) / height
        grouped[annotation["image_id"]].append(
            f"{class_index[annotation['category_id']]} {cx:.6f} {cy:.6f} {w / width:.6f} {h / height:.6f}"
        )
    written: dict[str, int] = {}
    for image_id, rows in grouped.items():
        stem = Path(images[image_id]["file_name"]).stem
        (labels_dir / f"{stem}.txt").write_text("\n".join(rows) + ("\n" if rows else ""), encoding="utf-8")
        written[str(image_id)] = len(rows)
    (out / "dataset.json").write_text(json.dumps({
        "images": [{"id": i, "file_name": im["file_name"], "width": im["width"], "height": im["height"]}
                   for i, im in images.items()],
        "classes": [c["name"] for c in classes],
    }, indent=1), encoding="utf-8")
    return written


def yolo_to_coco(dataset: dict, labels: dict[str, list[str]]) -> dict:
    """Inverse of `coco_to_yolo` for the subset of fields it writes."""
    class_names = dataset["classes"]
    coco = {
        "images": [dict(image) for image in dataset["images"]],
        "categories": [{"id": i + 1, "name": name} for i, name in enumerate(class_names)],
        "annotations": [],
    }
    by_id = {str(image["id"]): image for image in dataset["images"]}
    annotation_id = 1
    for image_id, rows in labels.items():
        image = by_id[str(image_id)]
        width, height = image["width"], image["height"]
        for row in rows:
            parts = row.split()
            if len(parts) != 5:
                continue
            cls, cx, cy, w, h = int(parts[0]), *map(float, parts[1:])
            bw, bh = w * width, h * height
            coco["annotations"].append({
                "id": annotation_id,
                "image_id": image["id"],
                "category_id": cls + 1,
                "bbox": [cx * width - bw / 2, cy * height - bh / 2, bw, bh],
                "area": bw * bh,
                "iscrowd": 0,
            })
            annotation_id += 1
    return coco

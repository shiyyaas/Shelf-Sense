"""Dataset validation: cheap checks that catch the expensive mistakes."""

from __future__ import annotations

from dataclasses import dataclass, field

MIN_AREA_PX = 4.0


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors

    def as_dict(self) -> dict:
        return {"ok": self.ok, "errors": self.errors, "warnings": self.warnings, "stats": self.stats}


def validate_coco(coco: dict, min_area: float = MIN_AREA_PX, max_class_imbalance: float = 40.0) -> Report:
    report = Report()
    images = {image["id"]: image for image in coco.get("images", [])}
    categories = {category["id"]: category["name"] for category in coco.get("categories", [])}
    if not images:
        report.errors.append("no images")
    if not categories:
        report.errors.append("no categories")

    class_counts: dict[str, int] = {name: 0 for name in categories.values()}
    seen_ids: set[int] = set()
    per_image = {image_id: 0 for image_id in images}

    for annotation in coco.get("annotations", []):
        annotation_id = annotation.get("id")
        if annotation_id in seen_ids:
            report.errors.append(f"duplicate annotation id {annotation_id}")
        seen_ids.add(annotation_id)
        image = images.get(annotation["image_id"])
        if image is None:
            report.errors.append(f"annotation {annotation_id} references unknown image")
            continue
        x, y, w, h = annotation["bbox"]
        if w <= 0 or h <= 0:
            report.errors.append(f"annotation {annotation_id} has non-positive size")
            continue
        if w * h < min_area:
            report.warnings.append(f"annotation {annotation_id} is tiny ({w * h:.1f}px^2)")
        if x < -1 or y < -1 or x + w > image["width"] + 1 or y + h > image["height"] + 1:
            report.errors.append(f"annotation {annotation_id} falls outside the image")
        name = categories.get(annotation["category_id"])
        if name is None:
            report.errors.append(f"annotation {annotation_id} references unknown category")
        else:
            class_counts[name] = class_counts.get(name, 0) + 1
        per_image[annotation["image_id"]] += 1

    empty = [image_id for image_id, count in per_image.items() if count == 0]
    if empty:
        report.warnings.append(f"{len(empty)} image(s) without annotations")
    non_zero = [count for count in class_counts.values() if count > 0]
    if non_zero and min(non_zero) > 0 and max(non_zero) / min(non_zero) > max_class_imbalance:
        report.warnings.append(
            f"class imbalance {max(non_zero) / min(non_zero):.1f}x exceeds {max_class_imbalance}x"
        )
    report.stats = {
        "images": len(images),
        "annotations": sum(per_image.values()),
        "classes": class_counts,
        "images_without_annotations": len(empty),
        "instances_per_image": round(sum(per_image.values()) / max(len(images), 1), 2),
    }
    return report

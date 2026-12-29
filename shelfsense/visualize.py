"""Annotated outputs: bounding boxes, slot polygons and the state that was assigned."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

STATE_COLOURS = {
    "occupied": (40, 160, 80),
    "low": (230, 170, 0),
    "empty": (220, 40, 40),
    "misplaced": (170, 60, 220),
    "obstructed": (90, 90, 90),
    "not_assessable": (120, 120, 140),
}


def render_overlay(image, observation: dict, out_path: str | Path) -> Path:
    canvas = Image.fromarray(image).convert("RGB")
    draw = ImageDraw.Draw(canvas)
    width, height = canvas.size

    for detection in observation.get("detections", []):
        x1, y1, x2, y2 = (float(v) for v in detection["box"])
        x1, x2 = sorted((max(0.0, min(x1, width - 1)), max(0.0, min(x2, width - 1))))
        y1, y2 = sorted((max(0.0, min(y1, height - 1)), max(0.0, min(y2, height - 1))))
        draw.rectangle([x1, y1, x2, y2], outline=(0, 0, 0), width=1)

    for slot_id, result in observation.get("slots", {}).items():
        polygon = observation.get("slot_polygons", {}).get(slot_id)
        if not polygon:
            continue
        points = [(x * width, y * height) for x, y in polygon]
        colour = STATE_COLOURS.get(result["state"], (0, 0, 0))
        draw.line(points + [points[0]], fill=colour, width=3)
        draw.text((points[0][0] + 3, points[0][1] + 2), f"{slot_id}:{result['state']}", fill=colour)

    counting = observation.get("counting", {})
    header = (
        f"{observation.get('observation_id', '')} | {observation.get('model', {}).get('name', '')} | "
        f"counting={counting.get('state', '')} total={sum(counting.get('counts', {}).values())}"
    )
    draw.rectangle([0, 0, width, 16], fill=(255, 255, 255))
    draw.text((4, 2), header, fill=(0, 0, 0))

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    return out

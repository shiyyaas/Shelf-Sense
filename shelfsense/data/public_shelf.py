"""Licence-clean public shelf data with recorded provenance.

Two shapes are supported:

- a parquet pack of real store captures with COCO boxes (CC-BY-4.0), and
- the synthetic renderer in `shelfsense.data.synthetic`.

Nothing here redistributes third-party imagery. Images are fetched at run time from
the published URL, hashed, and reported alongside the licence and attribution so a
result can be withdrawn if the source changes.
"""

from __future__ import annotations

import hashlib
import io
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

DATTO_URL = (
    "https://huggingface.co/datasets/DattoResearch/028-retail-shelf-logistics-dense-sample"
    "/resolve/main/sample-train.parquet"
)
DATTO_LICENCE = "CC-BY-4.0"
DATTO_ATTRIBUTION = "ShelfWise SKUs_on_shelves_PL — CC-BY-4.0; Polish store shelf captures, COCO boxes"


@dataclass
class ShelfImage:
    """One shelf capture with product boxes and full provenance."""

    image_id: str
    image: np.ndarray
    boxes: list[tuple[float, float, float, float]]
    label: str = "product"
    source: str = "real-public"
    licence: str = ""
    attribution: str = ""
    source_url: str = ""
    extra: dict = field(default_factory=dict)

    def ground_truth(self) -> dict[str, list]:
        from shelfsense.evaluation.detection import GroundTruth

        return {self.image_id: [GroundTruth(box, self.label) for box in self.boxes]}


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def download(url: str, cache_dir: Path, timeout: int = 180) -> Path:
    """Fetch `url` into `cache_dir`, reusing an existing file of the same name."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    name = url.rstrip("/").split("/")[-1].split("?")[0]
    dest = cache_dir / name
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    # A partial write must never be cached as a complete file: a truncated parquet
    # then fails deep inside pyarrow with an unhelpful "magic bytes" error. Large
    # shards also drop mid-transfer here, so resume with a Range request instead of
    # restarting, and only publish the file once its length matches.
    partial = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, 7):
        have = partial.stat().st_size if partial.exists() else 0
        headers = {"User-Agent": "ShelfSenseResearch/1.0"}
        if have:
            headers["Range"] = f"bytes={have}-"
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                mode = "ab" if have and response.status == 206 else "wb"
                with open(partial, mode) as handle:
                    while chunk := response.read(1 << 20):
                        handle.write(chunk)
                total = response.headers.get("Content-Range", "").rpartition("/")[2]
                expected = int(total) if total.isdigit() else response.headers.get("Content-Length")
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == 6:
                partial.unlink(missing_ok=True)
                raise
            time.sleep(min(2 ** attempt, 20))
            continue
        written = partial.stat().st_size
        if expected is None or written == int(expected):
            partial.replace(dest)
            return dest
        if attempt == 6:
            partial.unlink(missing_ok=True)
            raise RuntimeError(f"{url}: downloaded {written} of {expected} bytes after {attempt} attempts")
        time.sleep(1)
    raise RuntimeError(f"{url}: download failed")


def _boxes_from_1000(raw: str | list, width: int, height: int) -> list[tuple[float, float, float, float]]:
    """Convert `bbox_1000` to absolute pixel xyxy.

    The pack normalises both axes to 0-1000 (a square space), not to the aspect
    ratio, and the tuple is [x1, y1, x2, y2]. Verified against the pack's
    `point_1000` centre: box centres equal the recorded points to within rounding.
    """
    items = json.loads(raw) if isinstance(raw, str) else raw
    boxes = []
    for item in items:
        x1, y1, x2, y2 = item["bbox_1000"]
        boxes.append((x1 / 1000 * width, y1 / 1000 * height, x2 / 1000 * width, y2 / 1000 * height))
    return boxes


def load_datto_sample(cache_dir: Path, limit: int | None = 40, min_boxes: int = 5) -> list[ShelfImage]:
    """Load the CC-BY-4.0 real shelf pack (100 rows, boxes plus SKU labels)."""
    import pyarrow.parquet as pq

    path = download(DATTO_URL, cache_dir)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    table = pq.read_table(path)
    images: list[ShelfImage] = []
    for row in table.to_pylist():
        if limit is not None and len(images) >= limit:
            break
        if row.get("kind") != "image" or not row.get("image_webp"):
            continue
        count = int(row.get("annotation_count") or 0)
        if count < min_boxes:
            continue
        image = Image.open(io.BytesIO(row["image_webp"])).convert("RGB")
        array = np.asarray(image)
        boxes = _boxes_from_1000(row["annotations_json"], image.width, image.height)
        labels = sorted({item["label"] for item in json.loads(row["annotations_json"])})
        images.append(ShelfImage(
            image_id=str(row["sample_id"]),
            image=array,
            boxes=boxes,
            source="real-public",
            licence=row.get("license") or DATTO_LICENCE,
            attribution=row.get("attribution") or DATTO_ATTRIBUTION,
            source_url=row.get("source_url") or DATTO_URL,
            extra={"pack_sha256": digest, "pack_url": DATTO_URL, "sku_labels": labels[:8],
                   "unique_skus": len(labels)},
        ))
    if not images:
        raise RuntimeError("no usable rows found in the public shelf pack")
    return images


def provenance(images: list[ShelfImage]) -> dict:
    """Summarise where a set came from, for the results file."""
    if not images:
        return {}
    first = images[0]
    return {
        "source": first.source,
        "licence": first.licence,
        "attribution": first.attribution,
        "pack_url": first.extra.get("pack_url"),
        "pack_sha256": first.extra.get("pack_sha256"),
        "images": len(images),
        "boxes": sum(len(item.boxes) for item in images),
    }


SKU110K_SHARDS = {
    "test": "https://huggingface.co/datasets/benjamintli/sku110k/resolve/main/data/test-00000-of-00007.parquet",
    "validation": "https://huggingface.co/datasets/benjamintli/sku110k/resolve/main/data/validation-00000-of-00002.parquet",
}
SKU110K_SHARD = SKU110K_SHARDS["test"]
SKU110K_LICENCE = "CC-BY-NC-2.0 (upstream SKU-110K: research use only)"
SKU110K_ATTRIBUTION = "SKU-110K (Goldman et al., CVPR 2019), redistributed by benjamintli on the Hub"


def load_sku110k(cache_dir: Path, limit: int | None = 40, min_boxes: int = 20,
                 split: str = "test") -> list[ShelfImage]:
    """Load a fully annotated SKU-110K shard.

    SKU-110K annotates every visible product, so this set supports precision and AP.
    The licence is non-commercial, so it may measure research models and may not be
    used for weights shipped to a retailer (decision D04).

    `split="validation"` exists so that confidence thresholds and other operating
    points can be chosen without touching the test images that results are reported on.
    """
    import pyarrow.parquet as pq

    if split not in SKU110K_SHARDS:
        raise ValueError(f"unknown SKU-110K split {split!r}; expected one of {sorted(SKU110K_SHARDS)}")
    shard_url = SKU110K_SHARDS[split]
    path = download(shard_url, cache_dir)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    table = pq.read_table(path)
    images: list[ShelfImage] = []
    for index, row in enumerate(table.to_pylist()):
        if limit is not None and len(images) >= limit:
            break
        payload = row.get("image") or {}
        raw = payload.get("bytes") if isinstance(payload, dict) else payload
        if not raw:
            continue
        boxes_raw = (row.get("objects") or {}).get("bbox") or []
        if len(boxes_raw) < min_boxes:
            continue
        image = Image.open(io.BytesIO(raw)).convert("RGB")
        boxes = [(float(x), float(y), float(x) + float(w), float(y) + float(h)) for x, y, w, h in boxes_raw]
        images.append(ShelfImage(
            image_id=f"sku110k-{split}-{index:04d}",
            image=np.asarray(image),
            boxes=boxes,
            source="real-public",
            licence=SKU110K_LICENCE,
            attribution=SKU110K_ATTRIBUTION,
            source_url=shard_url,
            extra={"pack_sha256": digest, "pack_url": shard_url, "full_annotation": True,
                   "split": split},
        ))
    if not images:
        raise RuntimeError("no usable rows found in the SKU-110K shard")
    return images

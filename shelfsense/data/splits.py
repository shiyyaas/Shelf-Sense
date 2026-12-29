"""Leakage-safe splitting.

Frames from one capture session on one bay are near-identical, so splitting
randomly by image inflates every score (PLAN 5.2). Groups are (session, bay); a
group is never split across train/validation/test. A perceptual-hash check then
refuses to ship a split whose groups still contain near-duplicates in different
partitions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image


@dataclass(frozen=True)
class Record:
    image_id: str
    session: str
    bay: str
    skus: tuple[str, ...] = ()
    path: str = ""

    @property
    def group(self) -> str:
        return f"{self.session}/{self.bay}"

    def as_dict(self) -> dict:
        return {"image_id": self.image_id, "session": self.session, "bay": self.bay,
                "skus": list(self.skus), "path": self.path}


@dataclass
class SplitResult:
    train: list[Record]
    val: list[Record]
    test: list[Record]
    report: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "train": [r.as_dict() for r in self.train],
            "val": [r.as_dict() for r in self.val],
            "test": [r.as_dict() for r in self.test],
            "report": self.report,
        }


def dhash(path: str | Path, size: int = 8) -> int:
    """Difference hash: 64-bit fingerprint that survives re-encoding."""
    image = Image.open(path).convert("L").resize((size + 1, size), Image.BILINEAR)
    pixels = np.asarray(image, dtype=np.int16)
    diff = pixels[:, 1:] > pixels[:, :-1]
    value = 0
    for bit in diff.flatten():
        value = (value << 1) | int(bit)
    return value


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def split_records(
    records: list[Record],
    ratios: tuple[float, float, float] = (0.7, 0.15, 0.15),
    seed: int = 0,
    near_duplicate_threshold: int = 4,
    strict: bool = True,
) -> SplitResult:
    if abs(sum(ratios) - 1.0) > 1e-6:
        raise ValueError("ratios must sum to 1")
    groups: dict[str, list[Record]] = {}
    for record in records:
        groups.setdefault(record.group, []).append(record)

    keys = sorted(groups)
    rng = np.random.default_rng(seed)
    rng.shuffle(keys)
    total = len(records)
    targets = {"train": ratios[0] * total, "val": ratios[1] * total, "test": ratios[2] * total}
    assigned: dict[str, list[Record]] = {"train": [], "val": [], "test": []}

    for key in keys:
        split = max(targets, key=lambda name: targets[name] - len(assigned[name]))
        assigned[split].extend(groups[key])

    duplicates = _cross_split_duplicates(assigned, near_duplicate_threshold)
    class_coverage = {
        split: sorted({sku for record in items for sku in record.skus})
        for split, items in assigned.items()
    }
    report = {
        "seed": seed,
        "ratios": list(ratios),
        "groups": len(groups),
        "counts": {split: len(items) for split, items in assigned.items()},
        "class_coverage": class_coverage,
        "cross_split_near_duplicates": duplicates,
    }
    if duplicates and strict:
        raise ValueError(f"near-duplicate images span splits: {duplicates[:5]}")
    return SplitResult(train=assigned["train"], val=assigned["val"], test=assigned["test"], report=report)


def _cross_split_duplicates(assigned: dict[str, list[Record]], threshold: int) -> list[dict]:
    hashes: dict[str, tuple[str, int]] = {}
    conflicts: list[dict] = []
    for split, records in assigned.items():
        for record in records:
            if not record.path or not Path(record.path).exists():
                continue
            digest = dhash(record.path)
            for other_split, other_digest in hashes.values():
                if other_split != split and hamming(digest, other_digest) <= threshold:
                    conflicts.append({"image_id": record.image_id, "split": split,
                                      "conflicts_with_split": other_split})
            hashes[record.image_id] = (split, digest)
    return conflicts


def assert_no_group_leakage(result: SplitResult) -> None:
    seen: dict[str, str] = {}
    for split, records in (("train", result.train), ("val", result.val), ("test", result.test)):
        for record in records:
            if record.group in seen and seen[record.group] != split:
                raise ValueError(f"group {record.group} appears in {seen[record.group]} and {split}")
            seen[record.group] = split

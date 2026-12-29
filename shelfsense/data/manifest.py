"""Dataset manifests: licence, provenance and split sizes travel with the data."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from .schema import validate

MANIFEST_SCHEMA = "manifest.schema.json"


@dataclass(frozen=True)
class Manifest:
    dataset_id: str
    origin: str
    version: str
    license: str
    commercial_use: bool
    classes: tuple[str, ...]
    images: int
    splits: dict[str, int] = field(default_factory=dict)
    annotation_format: str = ""
    sharing: str = ""
    source_url: str = ""
    capture_conditions: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, payload: dict) -> "Manifest":
        validate(payload, MANIFEST_SCHEMA)
        return cls(
            dataset_id=payload["dataset_id"],
            origin=payload["origin"],
            version=payload["version"],
            license=payload["license"],
            commercial_use=payload["commercial_use"],
            classes=tuple(payload["classes"]),
            images=payload["images"],
            splits=dict(payload.get("splits", {})),
            annotation_format=payload.get("annotation_format", ""),
            sharing=payload.get("sharing", ""),
            source_url=payload.get("source_url", ""),
            capture_conditions=dict(payload.get("capture_conditions", {})),
        )

    @classmethod
    def from_file(cls, path: str | Path) -> "Manifest":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    def require_commercial_use(self) -> None:
        """Refuse to proceed when a dataset forbids commercial use.

        Research prototypes may use non-commercial data; a retail deployment may
        not. Callers must not silently ignore this.
        """
        if not self.commercial_use:
            raise PermissionError(
                f"dataset {self.dataset_id!r} is not cleared for commercial use "
                f"(licence: {self.license})"
            )


def sha256_file(path: str | Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        while block := fh.read(chunk):
            digest.update(block)
    return digest.hexdigest()

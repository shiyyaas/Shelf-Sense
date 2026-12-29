"""Locate and validate against the JSON Schemas committed with the research docs."""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

import jsonschema

DEFAULT_SCHEMA_DIR = Path(__file__).resolve().parents[2] / "docs" / "research" / "schemas"


def schema_dir() -> Path:
    return Path(os.environ.get("SHELFSENSE_SCHEMA_DIR", DEFAULT_SCHEMA_DIR))


@lru_cache(maxsize=None)
def _load(name: str) -> dict:
    path = schema_dir() / name
    if not path.exists():
        raise FileNotFoundError(f"schema not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def validate(payload: dict, schema_name: str) -> None:
    """Raise jsonschema.ValidationError if `payload` violates `schema_name`."""
    jsonschema.validate(instance=payload, schema=_load(schema_name))

"""Latency and footprint summaries (p50/p95 reported; never a single average)."""

from __future__ import annotations

import resource
from dataclasses import dataclass

import numpy as np


@dataclass
class LatencySummary:
    n: int
    p50_ms: float
    p95_ms: float
    mean_ms: float
    min_ms: float
    max_ms: float

    def as_dict(self) -> dict:
        return {
            "n": self.n,
            "p50_ms": round(self.p50_ms, 2),
            "p95_ms": round(self.p95_ms, 2),
            "mean_ms": round(self.mean_ms, 2),
            "min_ms": round(self.min_ms, 2),
            "max_ms": round(self.max_ms, 2),
        }


def summarize(timings_ms: list[float]) -> LatencySummary:
    if not timings_ms:
        raise ValueError("no timings")
    array = np.array(timings_ms, dtype=float)
    return LatencySummary(
        n=int(array.size),
        p50_ms=float(np.percentile(array, 50)),
        p95_ms=float(np.percentile(array, 95)),
        mean_ms=float(array.mean()),
        min_ms=float(array.min()),
        max_ms=float(array.max()),
    )


def peak_rss_mb() -> float:
    """Peak resident set size of this process, in MiB."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0

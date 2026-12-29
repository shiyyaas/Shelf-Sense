#!/usr/bin/env python3
"""Render SVG charts from a benchmark results file.

SVG is text, so the charts are diffable and carry no binary assets. Data comes from
`results.json`; the values plotted are exactly the values in that file.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

WIDTH, HEIGHT = 720, 300
PAD_LEFT, PAD_TOP, PAD_RIGHT, PAD_BOTTOM = 170, 40, 30, 60
BAR_H = 18
GAP = 12


def _bar_chart(title: str, rows: list[tuple[str, float, float]], unit: str, max_value: float) -> str:
    plot_w = WIDTH - PAD_LEFT - PAD_RIGHT
    height = PAD_TOP + len(rows) * (BAR_H * 2 + GAP) + PAD_BOTTOM
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" font-family="sans-serif" font-size="12">',
        f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>',
        f'<text x="{PAD_LEFT}" y="22" font-size="14" font-weight="bold">{title}</text>',
    ]
    for index, (label, primary, secondary) in enumerate(rows):
        y = PAD_TOP + index * (BAR_H * 2 + GAP)
        parts.append(f'<text x="8" y="{y + BAR_H}" fill="#222">{label}</text>')
        for offset, (value, colour) in enumerate(((primary, "#2b6cb0"), (secondary, "#90cdf4"))):
            width = 0 if max_value <= 0 else max(1.0, plot_w * value / max_value)
            parts.append(
                f'<rect x="{PAD_LEFT}" y="{y + offset * BAR_H}" width="{width:.1f}" height="{BAR_H - 3}" '
                f'fill="{colour}" rx="2"/>'
            )
            parts.append(
                f'<text x="{PAD_LEFT + width + 6:.1f}" y="{y + offset * BAR_H + BAR_H - 7}" fill="#333">'
                f'{value:g} {unit}</text>'
            )
    parts.append(f'<text x="{PAD_LEFT}" y="{height - 16}" fill="#666">'
                 f'dark = p50, light = p95; values copied from results.json</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    src = Path(args[0] if args else "docs/research/assets/benchmark-cpu/results.json")
    out_dir = src.parent
    results = json.loads(src.read_text())

    latency_rows = []
    for name, entry in results["detectors"].items():
        lat = entry.get("latency") or {}
        if lat.get("p50_ms") is None:
            continue
        latency_rows.append((name, float(lat["p50_ms"]), float(lat["p95_ms"])))
    if latency_rows:
        max_latency = max(max(p, s) for _, p, s in latency_rows)
        (out_dir / "latency.svg").write_text(
            _bar_chart("Inference latency per frame (CPU)", latency_rows, "ms", max_latency), encoding="utf-8"
        )

    quality_rows = []
    for name, entry in results["detectors"].items():
        pipe = entry.get("pipeline") or {}
        wape = (pipe.get("counting") or {}).get("wape")
        accuracy = (pipe.get("slots") or {}).get("accuracy")
        if wape is None or accuracy is None:
            continue
        quality_rows.append((name, float(accuracy) * 100, float(wape) * 100))
    if quality_rows:
        (out_dir / "quality.svg").write_text(
            _bar_chart("Slot accuracy (dark, higher better) vs count WAPE (light, lower better)",
                       quality_rows, "%", 100.0), encoding="utf-8"
        )
    print(f"charts written to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

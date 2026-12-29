"""Frame sampling and observation merging for uploaded video.

Two problems are solved here, both testable without a camera:

- sampling: which frames are worth analysing, and how far apart;
- merging: how to avoid counting the same product twice when it appears in
  several frames.

The merger associates detections frame to frame by IoU and counts only tracks seen
at least `min_hits` times. That is enough for a fixed camera and for a slow pan,
and it fails honestly (it under-counts when the camera moves fast) instead of
silently double counting.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from shelfsense.infer.base import Detection


def iou(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    inter_w = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    inter_h = max(0.0, min(ay2, by2) - max(ay1, by1))
    inter = inter_w * inter_h
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def sample_frame_indices(total_frames: int, fps: float, every_s: float) -> list[int]:
    """Evenly spaced frame indices, always including the first and the last."""
    if total_frames <= 0:
        return []
    step = max(1, int(round(fps * every_s)))
    indices = list(range(0, total_frames, step))
    if indices[-1] != total_frames - 1:
        indices.append(total_frames - 1)
    return indices


def frame_motion(previous: np.ndarray, current: np.ndarray) -> float:
    """Mean absolute difference between two greyscale frames, scaled to 0-1."""
    if previous.shape != current.shape:
        return 1.0
    a = previous.astype(np.float32).mean(axis=2)
    b = current.astype(np.float32).mean(axis=2)
    return float(np.abs(a - b).mean() / 255.0)


@dataclass
class Track:
    track_id: int
    box: tuple[float, float, float, float]
    hits: int = 1
    last_frame: int = 0
    score_sum: float = 0.0

    @property
    def mean_score(self) -> float:
        return self.score_sum / self.hits if self.hits else 0.0


@dataclass
class ObservationMerger:
    """Accumulate per-frame detections into stable tracks."""

    iou_threshold: float = 0.3
    min_hits: int = 2
    max_gap_frames: int = 2
    tracks: list[Track] = field(default_factory=list)
    _next_id: int = 0

    def add_frame(self, frame_index: int, detections: list[Detection]) -> None:
        used: set[int] = set()
        for detection in detections:
            best_index, best_iou = -1, self.iou_threshold
            for index, track in enumerate(self.tracks):
                if index in used or frame_index - track.last_frame > self.max_gap_frames:
                    continue
                overlap = iou(track.box, detection.box)
                if overlap >= best_iou:
                    best_index, best_iou = index, overlap
            if best_index >= 0:
                track = self.tracks[best_index]
                track.box = detection.box
                track.hits += 1
                track.last_frame = frame_index
                track.score_sum += detection.score
                used.add(best_index)
            else:
                self.tracks.append(Track(self._next_id, detection.box, 1, frame_index, detection.score))
                self._next_id += 1

    def stable_tracks(self) -> list[Track]:
        return [track for track in self.tracks if track.hits >= self.min_hits]

    def count(self, label: str = "product") -> int:
        return len(self.stable_tracks())

    def summary(self) -> dict:
        return {
            "frames_observed": max((t.last_frame for t in self.tracks), default=-1) + 1,
            "raw_detections": sum(t.hits for t in self.tracks),
            "tracks": len(self.tracks),
            "stable_tracks": len(self.stable_tracks()),
            "min_hits": self.min_hits,
            "iou_threshold": self.iou_threshold,
        }

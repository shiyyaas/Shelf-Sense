# R17 — Camera and video capture

**Status:** complete (research and rendered proof of concept; no camera hardware tested)
**Date:** 2026-12-29
**Work package:** R17
**Track:** A (public sources) with a Track B tail
**Depends on:** R05 (counting), R14 (CPU latency), R15 (prototype)
**Related:** [decisions.md](decisions.md) D12–D13, [risks.md](risks.md) K16, [16-pretrained-retail-models.md](16-pretrained-retail-models.md)

## 1. Question

How does ShelfSense acquire footage — for a demonstration today and for a retailer's
CCTV later — and how does it avoid counting the same product twice when one product
appears in several frames?

Narrowed during the work: "support live CCTV" is future scope in CORE.md, so this
study designs the capture boundary and proves the frame-sampling and de-duplication
logic on rendered clips. It does not add live monitoring to the initial product.

## 2. Prior work and repository context

- R05 fixed the counting contract: counts are *visible facings*, a blocked view
  freezes the last verified observation instead of writing zero, and every number
  carries its source.
- R14 measured CPU inference at 85 ms p50 at 640 px, so analysis of a handful of
  frames per upload is cheap; analysis of every frame of a 30 fps clip is not.
- R15 built the pipeline that turns one image into one observation.
- PLAN §1 keeps live camera monitoring out of scope, and Q02 (target device and
  resolution) is still open.

## 3. Search method

Sources: ONVIF, IETF RFCs, OpenCV, FFmpeg, GStreamer, MDN browser APIs, plus the
capture sections of the repositories screened in R01. Queries and counts are in
[search-log.csv](search-log.csv) (rows dated 2026-12-29, study R17).

## 4. Evidence and quality

| ID | Source | Label | Licence | Note |
|---|---|---|---|---|
| E37 | ONVIF | published | spec freely available | Open forum for IP-based physical security interfaces; Profile S (streaming), Profile T (advanced streaming), Profile M (analytics metadata) |
| E38 | RFC 2326 (RTSP) | published | IETF, free | Marked obsolete on the RFC page; RTSP 2.0 is RFC 7826 |
| E39 | OpenCV `VideoCapture` | published | Apache-2.0 | One API covers files, capture devices and "IP video stream" |
| E40 | FFmpeg protocols | published | LGPL/GPL build-dependent | Documents the `rtsp` demuxer and its options |
| E41 | MDN MediaRecorder / getUserMedia | published | CC-BY-SA (docs) | Browser capture needs a secure context (HTTPS) |

## 5. Results

### 5.1 Capture paths

| Path | How it is read | Effort | Fits initial scope |
|---|---|---|---|
| Uploaded image | HTTP multipart, decoded with Pillow | done (R15) | yes |
| Uploaded video file | Decode, sample frames, merge observations | low | yes |
| Browser webcam | `getUserMedia` + `MediaRecorder`, then the same upload path | low | optional demo only |
| USB camera on the server | OpenCV `VideoCapture(index)` | low | no (needs hardware attached to the server) |
| IP camera | OpenCV/FFmpeg `rtsp://…` stream | medium | future |
| NVR / multi-camera | ONVIF discovery, then per-camera RTSP | high | future |

Two facts drive the design. First, one library covers the first five rows: OpenCV's
`VideoCapture` opens a file, a device index or an IP video stream through the same
interface (E39), and FFmpeg exposes the same RTSP transport underneath (E40).
Second, the browser is a legitimate capture device but only over HTTPS (E41), which
matters if a demonstration runs from a laptop on a store network.

ONVIF matters for the future path because it is the standard interface retailers
already use for camera discovery and streaming profiles (E37). It does not remove
the need to hold per-camera credentials, and ONVIF conformance is a vendor claim
that has to be checked in the ONVIF conformance database rather than assumed.

### 5.2 Frame sampling

Sampling is not optional. At 30 fps a 60-second clip is 1,800 frames; at the
measured 85 ms per frame (R14) that is 153 seconds of CPU for one upload, and
consecutive frames add almost no information.

The implemented policy samples at a fixed interval, always keeping the first and
last frame, so a clip of any length yields a bounded amount of work. The interval
should be chosen from camera motion, not from clip length: two frames of the same
static shelf are redundant, while a fast pan needs denser sampling.

### 5.3 De-duplication (measured)

Same product, many frames. The merger associates detections frame to frame by IoU
and counts only tracks seen at least `min_hits` times. It was measured on a
rendered 3200×720 shelf panned through a 1280×720 window, using the colour-blob
detector so that the measurement isolates merging from detection quality:

| Step | Frames | Truth | Naive sum of frame counts | Merged | Merged error |
|---|---|---|---|---|---|
| 80 px | 25 | 43 | 460 (10.7×) | 60 | +39.5% |
| 160 px | 13 | 43 | 235 (5.5×) | 39 | −9.3% |
| 320 px | 7 | 43 | 125 (2.9×) | 31 | −27.9% |
| 640 px | 4 | 43 | 70 (1.6×) | 24 | −44.2% |

Reading: naive summation is not an option at any sampling rate — it inflates the
count by 1.6× to 10.7×. Merging lands within 10% at a 160 px step (12.5% of the
window width) and degrades in both directions. Too dense over-counts because the
detector fires twice on a slowly moving product and the duplicates are far enough
apart in time to become separate tracks; too sparse under-counts because a product
seen in a single frame fails `min_hits`.

This is a synthetic clip with a colour detector. It establishes that the merging
logic removes the dominant error and that sampling rate must be tuned, not that
ShelfSense counts real shelves to 10%.

### 5.4 Bandwidth, storage and latency

- A 1080p H.264 stream at 2 Mbit/s carries 2 × 3600 / 8 = 900 MB per hour.
- One 1080p JPEG frame is roughly 200–500 KB, so sampling one frame every 2 s for
  an hour costs 0.36–0.9 GB if every frame is stored — which is why only sampled
  frames and their overlays should be retained.
- Analysis cost is per sampled frame, not per second of video: 13 frames at 85 ms
  is about 1.1 s of CPU for the clip above.
- Uploading a 60-second clip over a store uplink is the slow part of a demo, not
  inference.

### 5.5 Placement, resolution and lighting

The measurement target is a product facing. A supermarket bay is about 1.2 m wide;
at 1920 px across that bay one pixel is 0.6 mm, so a 100 mm-wide pack is about
160 px wide, comfortably above the ~40 px at which the measured detector still
resolves instances (R14). A phone photo of one bay therefore beats a wide
whole-aisle shot, and a single 4K camera covering a whole aisle does not.

Reflections on fridge doors, top-shelf occlusion and mixed fluorescent/LED colour
are the known failure modes; R07 pre-registered the condition grid for measuring
them and remains blocked on store imagery.

### 5.6 Privacy and credentials

- Camera and NVR credentials must be stored server-side, never in the browser or a
  committed file. RTSP URLs commonly embed a username and password, which makes
  them secret material: they must not be logged.
- Store footage contains shoppers. The initial product only accepts footage the
  owner supplies, and any real deployment needs a retention policy and, in many
  jurisdictions, signage and a lawful basis.
- Prefer pulling a stream over the store LAN and analysing on-premises over
  uploading raw video to a hosted service.

## 6. Limitations

- No physical camera, NVR or ONVIF device was available; every claim about
  acquisition is from documentation, not from a device on a bench.
- The de-duplication measurement uses a rendered pan and a colour detector. Real
  footage adds rolling shutter, motion blur and compression artefacts.
- The 160 px sweet spot is specific to this window width and step; it is evidence
  that the parameter matters, not a value to hard-code.
- Bandwidth figures assume a fixed 2 Mbit/s stream; real streams are variable.

## 7. Decision

- **D12 — capture contract.** The product accepts uploaded images and uploaded
  videos. A browser webcam may be offered as a demonstration convenience. IP
  cameras, RTSP and ONVIF integration are designed for but not enabled without
  owner approval, because live monitoring is future scope in CORE.md.
- **D13 — video is sampled frames plus merging.** A video is analysed as sampled
  frames whose detections are merged into tracks; a product is counted once per
  track, and a track must be seen at least twice. Per-frame counts are never summed
  into a total.

Alternatives rejected: analysing every frame (cost grows linearly with clip length
for no accuracy gain), and treating each frame as an independent observation
(measured 1.6×–10.7× over-count).

## 8. Remaining questions

1. Which device will demonstrations use, and at what resolution? (owner, Q02)
2. Will the retailer allow on-premises analysis, or must footage leave the store?
   (owner and store)
3. What retention period is acceptable for stored frames and overlays? (owner)

## 9. Sources

- E37 ONVIF, https://www.onvif.org/ — accessed 2026-12-29.
- E38 RFC 2326, https://www.rfc-editor.org/rfc/rfc2326 — accessed 2026-12-29;
  the RFC Editor marks it obsolete in favour of RFC 7826.
- E39 OpenCV `cv::VideoCapture`,
  https://docs.opencv.org/4.x/d8/dfe/classcv_1_1VideoCapture.html — accessed 2026-12-29.
- E40 FFmpeg protocols, https://ffmpeg.org/ffmpeg-protocols.html — accessed 2026-12-29.
- E41 MDN MediaStream Recording API,
  https://developer.mozilla.org/en-US/docs/Web/API/MediaStream_Recording_API and
  https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia —
  accessed 2026-12-29.

## 10. Reproducibility

```bash
python3 benchmarks/run_video_poc.py --step 160 --out artifacts/video-poc
python3 -m pytest tests/test_video_merge.py -q
```

Implementation: `shelfsense/video.py` (`sample_frame_indices`, `frame_motion`,
`ObservationMerger`). Experiment row: X05-VIDEO-DEDUP. The step sweep above is four
runs of the same command with `--step 80|160|320|640`.

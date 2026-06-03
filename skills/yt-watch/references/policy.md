# Sampling Policy

The `PolicyEngine` chooses sampling parameters from the classified `VideoType`. Stage 1 supports `lecture` and `vlog`; later stages add the rest.

| VideoType | FPS strategy | Frame width | pHash hamming dedup | Whisper model | Notes |
|---|---|---|---|---|---|
| `lecture` | uniform 0.2 fps + scene-change anchors | 1600 px | ≤ 4 (aggressive) | `medium` | Slide-heavy → high res for vision-LLM legibility, aggressive dedup collapses static slides |
| `vlog` | uniform 0.4 fps | 640 px | ≤ 18 (weak) | `small` | Talking-head → cheap fast sample, weak dedup keeps continuity |
| `tutorial` *(Stage 2)* | scene + every 15s | 1600 px | ≤ 6 | `medium` | Code-heavy |
| `screencast` *(Stage 2)* | scene + every 30s | 1600 px | ≤ 4 | `small` | UI screencast |
| `talk` *(Stage 2)* | chapter + scene | 1280 px | ≤ 6 | `medium` | Keynote-style |
| `demo` *(Stage 2)* | scene + heatmap peaks | 1280 px | ≤ 8 | `small` | Product demo |
| `interview` *(Stage 3)* | speaker-change driven | 854 px | ≤ 10 | `medium` | Needs diarization |
| `podcast` *(Stage 3)* | 1 frame per chapter | 480 px | — | `medium` | Audio-first |

## Budget

`PolicyEngine.estimate(plan, duration)` returns `(frames, audio_minutes)`. If `frames > MAX_FRAMES` (default 400), the engine *tightens* the plan automatically: halves fps, then raises dedup threshold. The pre-flight estimate is what `yt_inspect` returns.

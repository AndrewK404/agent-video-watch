---
description: Preview the sampling plan for a YouTube URL without running the full pipeline.
argument-hint: <youtube-url>
---

The user wants to preview the sampling plan for a YouTube video — no downloading, no frame extraction.

URL: $1

Call `yt_inspect(url=$1)` and report:

- Title, channel, duration
- Detected video type and confidence
- Sampling plan (fps, frame width, dedup threshold, Whisper model)
- Estimated number of frames the run would produce
- Whether YouTube captions are available (if so, transcription is much faster)

Ask the user whether to proceed to `yt_process` or adjust the plan first.

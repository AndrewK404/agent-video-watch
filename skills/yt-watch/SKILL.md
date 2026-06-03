---
name: yt-watch
description: "Watch a YouTube video — extract transcript AND frames adapted to the video type. Use when the user shares a YouTube URL and asks to summarize it, find a specific moment, extract slides, pull quotes, or generally 'understand' a video. Also use when the user references a video they shared earlier in the conversation. NOT for downloading videos for redistribution, NOT for live streams, NOT for music-only audio extraction."
version: "0.1.0"
user-invocable: true
compatibility: Requires `uv`, `ffmpeg`, and `yt-dlp` installed locally. Internet access required.
---

# yt-watch

This skill turns a YouTube URL into a structured `VideoIndex` — a timeline of `[ts, text, frame_uri, chapter]` records — that you can query, summarize, or hand to a vision model.

## What it does

Given a URL, the MCP server:

1. **discovers** metadata, chapters, available captions (no download yet)
2. **classifies** the video into a type (`lecture`, `vlog` — more types in later stages)
3. **plans** a sampling strategy based on type and duration (see `references/policy.md`)
4. **fetches** audio only (never the full video for transcription)
5. **samples** frames using ffmpeg + scene-change detection + perceptual-hash dedup
6. **transcribes** via YouTube captions if available, falling back to faster-whisper
7. **aligns** everything into a single `VideoIndex`

You then receive paths to frames and a transcript timeline. Pass frames directly to a vision model (Claude, GPT-4o, Gemini) — this skill does NOT do OCR or vision description itself; that's the calling agent's job.

## Tools available (Stage 1)

- **`yt_inspect(url)`** — runs steps 1–3 only. Returns the classified type, the sampling plan, and an estimate of how many frames will be produced. Use this when the user wants a preview before committing to a full run.
- **`yt_process(url, plan_override?)`** — runs the full pipeline. Returns a `session_id` and a path to the `VideoIndex` JSONL. Idempotent — re-running on the same URL hits cache.
- **`yt_frames(session_id, start_ts, end_ts, max_n?)`** — returns up to `max_n` frames from the given time range. Use when the user asks about a specific moment.

## When to call which tool

| User says | Call |
|---|---|
| "Summarize this video: <url>" | `yt_process(url)`, then read the JSONL |
| "How many frames will this take?" | `yt_inspect(url)` |
| "What's shown around the 5-minute mark?" | `yt_frames(session_id, 290, 310)` |
| "Find the moment where they talk about X" | Read JSONL, grep `text`, then `yt_frames` around match |
| "Get me the slides from this lecture" | `yt_process(url)` — lecture policy is slide-optimized |

## Pre-flight check

Before running `yt_process` on a long video (>30 min), call `yt_inspect` first and confirm the plan with the user — frame extraction is the expensive step.

## References

- `references/policy.md` — the sampling policy table (fps, frame quality, dedup threshold per video type)
- `references/data-model.md` — `VideoIndex` schema

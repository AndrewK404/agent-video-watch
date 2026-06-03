# ytwatch (MCP server)

Python MCP server backing the `agent-video-watch` skill.

## Install

```sh
uv sync
```

Requires `ffmpeg` and `yt-dlp` on `PATH`:

```sh
brew install ffmpeg yt-dlp        # macOS
# or: apt install ffmpeg yt-dlp   # Debian/Ubuntu
```

## Run

```sh
uv run ytwatch
```

This starts the MCP server on stdio. Claude Code will launch it automatically when the plugin is enabled.

## Layout

```
src/ytwatch/
├── server.py             # FastMCP entrypoint, 3 tools
├── config.py             # paths, defaults
├── types.py              # dataclasses: VideoMeta, SamplingPlan, Segment, VideoIndex
├── pipeline/
│   ├── discover.py       # yt-dlp info → VideoMeta
│   ├── classify.py       # rule-based VideoType classifier
│   ├── policy.py         # PolicyEngine: VideoType → SamplingPlan
│   ├── fetch.py          # yt-dlp -f ba audio download
│   ├── sample.py         # ffmpeg + scdet + pHash dedup
│   ├── transcribe.py     # captions → faster-whisper fallback
│   └── align.py          # merge frames + transcript → VideoIndex
├── cache/manifest.py     # per-session cache keys
├── store/sqlite.py       # session DB
└── lib/
    ├── phash.py          # perceptual-hash dedup helpers
    └── ffmpeg.py         # ffmpeg subprocess helpers
```

## Test

```sh
uv run pytest
```

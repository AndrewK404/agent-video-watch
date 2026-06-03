# agent-video-watch

A Claude Code skill + MCP server that lets an agent **watch a YouTube video**: pulls the audio, classifies the content type, then runs an adaptive sampling policy that picks the right number of frames at the right quality for that type — so a lecture gets dense, high-resolution slide captures while a vlog gets sparse low-res ones.

The output is a single unified record per video: `[{ts, text, frame_uri, chapter, sponsor?, replay_score?, speaker?}]` that downstream agents can summarize, search, or query.

## Why

Existing YouTube MCPs either:
- only return transcripts (no visual), or
- extract frames at a fixed cadence (wasteful on talking-head video, sparse on slide-heavy lectures), or
- leave the sampling decision to the calling agent via prose instructions.

`agent-video-watch` enforces the sampling policy **server-side** based on a classified `VideoType`, with perceptual-hash deduplication so near-identical frames never reach the model.

## Status

🚧 In development. Roadmap:

- **Stage 1 (MVP)** — `lecture` + `vlog` types, faster-whisper transcription, pHash frame dedup, basic MCP tool surface.
- **Stage 2** — InnerTube + SponsorBlock + heatmap-driven sampling, chapter-anchored frames, silence-aware Whisper chunks, `tutorial` / `screencast` / `talk` / `demo` types, search tool.
- **Stage 3** — Speaker diarization (pyannote), `interview` / `podcast` types, export tool (SRT/VTT/Markdown), Vimeo/Twitch support.

## License

MIT.

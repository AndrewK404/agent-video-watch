# Data Model

## `VideoIndex` (JSONL, one record per segment)

Each line of `index.jsonl` is a `Segment` record:

```jsonc
{
  "id": "seg_0042",
  "session_id": "yt_dQw4w9WgXcQ_v1",
  "ts_start": 314.2,
  "ts_end": 322.8,
  "chapter": "Backpropagation",         // null if no chapters
  "text": "...что и даёт нам градиент...",
  "text_source": "captions",            // "captions" | "whisper"
  "frames": [
    {
      "path": "frames/00514.jpg",
      "ts": 315.0,
      "phash": "f3a18c2b...",
      "scene_change": true              // true if scdet anchored this frame
    }
  ]
}
```

The first line of `index.jsonl` is a header record:

```jsonc
{
  "kind": "header",
  "session_id": "yt_dQw4w9WgXcQ_v1",
  "url": "https://...",
  "title": "...",
  "channel": "...",
  "duration_s": 3600,
  "video_type": "lecture",
  "type_confidence": 0.82,
  "plan": { "fps": 0.2, "width": 1600, "phash_threshold": 4, "whisper_model": "medium" },
  "chapters": [ { "start": 0.0, "end": 312.4, "title": "Intro" } ],
  "stats": { "frames_kept": 87, "frames_dropped_dedup": 263, "audio_minutes": 60.0 }
}
```

## Storage layout

```
~/.ytwatch/
├── index.sqlite                     # sessions table — quick lookup by url
└── sessions/
    └── <session_id>/
        ├── meta.json                # full header record (same as JSONL line 1)
        ├── index.jsonl              # the VideoIndex
        ├── audio.m4a                # downloaded audio (cached)
        ├── manifest.json            # cache keys → outputs
        └── frames/
            ├── 00001.jpg
            └── ...
```

## `session_id`

Format: `yt_<video_id>_v<policy_version>`. Same URL + same policy version → same session, full cache reuse. Bumping the policy version invalidates the cache.

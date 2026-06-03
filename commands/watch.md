---
description: Watch a YouTube video — extract adaptive frames + transcript and prepare a structured index.
argument-hint: <youtube-url> [type-override]
---

The user wants you to watch a YouTube video and prepare a structured index they can ask follow-up questions about.

URL: $1
Optional type override (lecture | vlog): $2

Steps:

1. Call `yt_inspect(url=$1)` first. Report the classified type, planned frame count, and estimated audio length.
2. If the user provided $2, treat that as a type override and tell the user you'll use it.
3. If the video is longer than 30 minutes OR the planned frame count exceeds 200, summarize the plan and ask the user to confirm before proceeding.
4. Otherwise, call `yt_process(url=$1, plan_override=...)` and wait for it to finish.
5. When done, read the first line of `index.jsonl` (the header) and report: title, channel, duration, kept frames, transcript source.
6. Ask the user what they want to do with it (summarize, find a moment, extract slides, etc.).

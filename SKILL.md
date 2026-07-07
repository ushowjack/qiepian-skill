---
name: qiepian-skill
description: Local video clipping workflow for planning, generating, and verifying clip manifests and ffmpeg commands. Use when Codex needs to split long video or audio into clips, create short-form segments, validate clip time ranges, generate repeatable video slicing commands, or package clip metadata and subtitle sidecars.
---

# Qiepian Skill

## Overview

Use this skill to turn a video clipping request into a repeatable local workflow. Prefer existing media tools, especially `ffmpeg` and `ffprobe`, and keep clip decisions explicit in a manifest before generating commands.

## Workflow

1. Inspect the task inputs: source media path, requested clip count or topics, target duration, output directory, expected format, and whether subtitles or metadata are required.
2. If key inputs are missing, ask only for the missing decision that blocks execution. Otherwise infer a conservative default and state it.
3. Use `ffprobe` when media duration, streams, frame rate, or codec details affect the cut strategy.
4. Create or update a clip manifest before generating commands. Read `references/clip-manifest.md` when defining the manifest shape.
5. Generate commands with `scripts/build_ffmpeg_commands.py` when the request has explicit clip ranges. Read `references/ffmpeg-patterns.md` when commands need codec, subtitle, or accuracy adjustments.
6. Verify outputs by checking file existence, duration, stream layout, and a small sample when possible.
7. Keep generated assets in a clear output directory and avoid overwriting source media.

## Live Transcript Slice Arrangement

Use this mode when the user provides timestamped livestream, interview, or oral transcript text and wants short-video slice scripts.

1. Read `references/input-template.md`, `references/plan-schema.md`, `references/output-contract.md`, `references/style-guide.md`, and `references/filler-dictionary.md`.
2. Parse the transcript with `python3 scripts/slice_arranger.py parse <input.txt>`.
3. Use the parsed line records and filler candidates to create a broad candidate pool, then cluster by real takeaway and remove weak/repetitive cards before writing the JSON plan. Prefer more usable cards over only the top few highlights, but repeat a topic only when the angle, evidence, or viewer action is materially different.
4. Render final output with `python3 scripts/slice_arranger.py render <input.txt> <plan.json>`.
5. Validate final output with `python3 scripts/slice_arranger.py validate <input.txt> <output.txt>`.
6. Return only validated batch output unless validation fails.

Never hand-write final masked transcript lines. Let the script render from the original input.

## Command Generation

Use the command builder for manifest-driven work:

```bash
python3 scripts/build_ffmpeg_commands.py clips.json
python3 scripts/build_ffmpeg_commands.py clips.json --write-shell exports/cut.sh
```

The script prints shell-safe `ffmpeg` commands and validates clip ids, time ranges, source paths, and output names. It does not execute commands by default.

## Defaults

- Use stream copy for fast, lossless cuts when approximate keyframe-aligned boundaries are acceptable.
- Re-encode when exact frame-level cuts, burned subtitles, filters, or cross-codec compatibility are required.
- Keep source-derived metadata sidecars next to the exported clips when the user needs review, upload, or downstream editing.
- Prefer JSON manifests for automation and CSV only for spreadsheet handoff.

## References

- Read `references/clip-manifest.md` for manifest schema and naming rules.
- Read `references/ffmpeg-patterns.md` for command patterns and cut-quality tradeoffs.

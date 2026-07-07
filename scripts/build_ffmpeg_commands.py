#!/usr/bin/env python3
"""Build shell-safe ffmpeg clipping commands from a JSON manifest."""

from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


TIME_RE = re.compile(r"^\d+(?::\d{1,2}){0,2}(?:\.\d{1,3})?$")
CLIP_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")


@dataclass(frozen=True)
class Clip:
    clip_id: str
    start_seconds: float
    end_seconds: float
    extension: str

    @property
    def start(self) -> str:
        return format_time(self.start_seconds)

    @property
    def end(self) -> str:
        return format_time(self.end_seconds)


def parse_time(value: Any, field_name: str) -> float:
    if isinstance(value, (int, float)):
        seconds = float(value)
    elif isinstance(value, str):
        raw = value.strip()
        if not TIME_RE.match(raw):
            raise ValueError(f"{field_name} has invalid time format: {value!r}")
        parts = [float(part) for part in raw.split(":")]
        if len(parts) == 1:
            seconds = parts[0]
        elif len(parts) == 2:
            minutes, sec = parts
            seconds = minutes * 60 + sec
        elif len(parts) == 3:
            hours, minutes, sec = parts
            seconds = hours * 3600 + minutes * 60 + sec
        else:
            raise ValueError(f"{field_name} has too many time components: {value!r}")
    else:
        raise ValueError(f"{field_name} must be a number or string")

    if seconds < 0:
        raise ValueError(f"{field_name} must be non-negative")
    return seconds


def format_time(seconds: float) -> str:
    millis = round(seconds * 1000)
    hours, remainder = divmod(millis, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    whole_seconds, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d}.{millis:03d}"


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        raise ValueError(f"manifest is not valid JSON: {exc}") from exc

    if not isinstance(data, dict):
        raise ValueError("manifest root must be an object")
    return data


def parse_manifest(data: dict[str, Any]) -> tuple[Path, Path, list[Clip]]:
    source = data.get("source")
    output_dir = data.get("output_dir")
    defaults = data.get("defaults", {})
    raw_clips = data.get("clips")

    if not isinstance(source, str) or not source.strip():
        raise ValueError("source must be a non-empty string")
    if not isinstance(output_dir, str) or not output_dir.strip():
        raise ValueError("output_dir must be a non-empty string")
    if not isinstance(defaults, dict):
        raise ValueError("defaults must be an object when provided")
    if not isinstance(raw_clips, list) or not raw_clips:
        raise ValueError("clips must be a non-empty array")

    extension = str(defaults.get("extension", "mp4")).lstrip(".")
    if not extension or "/" in extension:
        raise ValueError("defaults.extension must be a simple file extension")

    clips: list[Clip] = []
    seen_ids: set[str] = set()
    for index, raw_clip in enumerate(raw_clips, start=1):
        if not isinstance(raw_clip, dict):
            raise ValueError(f"clips[{index}] must be an object")

        clip_id = str(raw_clip.get("id", "")).strip()
        if not clip_id:
            raise ValueError(f"clips[{index}].id is required")
        if not CLIP_ID_RE.match(clip_id):
            raise ValueError(f"clips[{index}].id contains unsafe characters: {clip_id!r}")
        if clip_id in seen_ids:
            raise ValueError(f"duplicate clip id: {clip_id}")
        seen_ids.add(clip_id)

        start = parse_time(raw_clip.get("start"), f"clips[{index}].start")
        if "end" in raw_clip:
            end = parse_time(raw_clip["end"], f"clips[{index}].end")
        elif "duration" in raw_clip:
            end = start + parse_time(raw_clip["duration"], f"clips[{index}].duration")
        else:
            raise ValueError(f"clips[{index}] must include end or duration")
        if end <= start:
            raise ValueError(f"clips[{index}] end must be after start")

        clip_extension = str(raw_clip.get("extension", extension)).lstrip(".")
        if not clip_extension or "/" in clip_extension:
            raise ValueError(f"clips[{index}].extension must be a simple file extension")

        clips.append(Clip(clip_id, start, end, clip_extension))

    return Path(source), Path(output_dir), clips


def build_commands(source: Path, output_dir: Path, clips: list[Clip], mode: str) -> list[str]:
    commands = [f"mkdir -p {shlex.quote(str(output_dir))}"]
    for clip in clips:
        output_path = output_dir / f"{clip.clip_id}.{clip.extension}"
        if mode == "stream-copy":
            args = [
                "ffmpeg",
                "-hide_banner",
                "-y",
                "-ss",
                clip.start,
                "-to",
                clip.end,
                "-i",
                str(source),
                "-map",
                "0",
                "-c",
                "copy",
                str(output_path),
            ]
        else:
            args = [
                "ffmpeg",
                "-hide_banner",
                "-y",
                "-i",
                str(source),
                "-ss",
                clip.start,
                "-to",
                clip.end,
                "-map",
                "0",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "18",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                str(output_path),
            ]
        commands.append(" ".join(shlex.quote(arg) for arg in args))
    return commands


def infer_mode(data: dict[str, Any], override: str | None) -> str:
    if override:
        return override
    defaults = data.get("defaults", {})
    mode = defaults.get("mode", "stream-copy") if isinstance(defaults, dict) else "stream-copy"
    if mode not in {"stream-copy", "reencode"}:
        raise ValueError("mode must be stream-copy or reencode")
    return mode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Path to a clip manifest JSON file.")
    parser.add_argument(
        "--mode",
        choices=["stream-copy", "reencode"],
        help="Override defaults.mode from the manifest.",
    )
    parser.add_argument("--write-shell", type=Path, help="Write commands to a shell script.")
    args = parser.parse_args()

    try:
        data = load_manifest(args.manifest)
        mode = infer_mode(data, args.mode)
        source, output_dir, clips = parse_manifest(data)
        commands = build_commands(source, output_dir, clips, mode)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    output = "\n".join(commands) + "\n"
    if args.write_shell:
        args.write_shell.parent.mkdir(parents=True, exist_ok=True)
        args.write_shell.write_text("#!/usr/bin/env bash\nset -euo pipefail\n\n" + output, encoding="utf-8")
        print(f"wrote {args.write_shell}")
    else:
        print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

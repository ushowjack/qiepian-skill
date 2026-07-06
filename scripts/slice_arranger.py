#!/usr/bin/env python3
"""Arrange timestamped live transcripts into validated short-video slice text."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


TIMESTAMP_LINE_RE = re.compile(
    r"^(?P<timestamp>(?:\d{1,2}:)?\d{1,2}:\d{2}(?:\.\d{1,3})? - (?:\d{1,2}:)?\d{1,2}:\d{2}(?:\.\d{1,3})?) (?P<text>.*)$"
)

FILLERS: dict[str, tuple[str, ...]] = {
    "hard_filler": (
        "怎么说呢",
        "你知道吧",
        "就是说",
        "呃呃",
        "嗯嗯",
        "对吧",
        "是吧",
        "嗯",
        "啊",
        "呃",
        "额",
    ),
    "soft_filler": (
        "大家可以看到",
        "我跟你讲",
        "所以说",
        "我觉得",
        "然后",
        "其实",
        "那么",
        "这个",
        "那个",
    ),
    "repeat_filler": (
        "对对对",
        "是是是",
        "好好好",
        "来来来",
    ),
}


@dataclass(frozen=True)
class TranscriptLine:
    line_id: str
    timestamp: str
    text: str


@dataclass(frozen=True)
class MaskCandidate:
    start: int
    end: int
    text: str
    kind: str


def parse_transcript(raw_text: str) -> list[TranscriptLine]:
    records: list[TranscriptLine] = []
    for raw_line in raw_text.splitlines():
        if not raw_line.strip():
            continue
        match = TIMESTAMP_LINE_RE.match(raw_line)
        if not match:
            raise ValueError(f"invalid timestamp line: {raw_line!r}")
        records.append(
            TranscriptLine(
                line_id=f"L{len(records) + 1:06d}",
                timestamp=match.group("timestamp"),
                text=match.group("text"),
            )
        )
    if not records:
        raise ValueError("transcript contains no timestamp lines")
    return records


def detect_fillers(text: str) -> list[MaskCandidate]:
    terms: list[tuple[str, str]] = []
    for kind, values in FILLERS.items():
        for value in values:
            terms.append((value, kind))
    terms.sort(key=lambda item: len(item[0]), reverse=True)

    occupied = [False] * len(text)
    candidates: list[MaskCandidate] = []
    for term, kind in terms:
        start = 0
        while True:
            index = text.find(term, start)
            if index == -1:
                break
            end = index + len(term)
            if not any(occupied[index:end]):
                for pos in range(index, end):
                    occupied[pos] = True
                candidates.append(MaskCandidate(index, end, term, kind))
            start = index + 1

    candidates.sort(key=lambda candidate: (candidate.start, candidate.end))
    return candidates


def load_plan(raw_json: str) -> dict[str, Any]:
    try:
        plan = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        raise ValueError(f"plan is not valid JSON: {exc}") from exc
    if not isinstance(plan, dict):
        raise ValueError("plan root must be an object")
    clips = plan.get("clips")
    if not isinstance(clips, list) or not clips:
        raise ValueError("plan.clips must be a non-empty array")
    return plan


def _records_by_id(source_text: str) -> dict[str, TranscriptLine]:
    return {record.line_id: record for record in parse_transcript(source_text)}


def _normalize_ranges(raw_ranges: Any, text_length: int) -> list[tuple[int, int]]:
    if raw_ranges is None:
        return []
    if not isinstance(raw_ranges, list):
        raise ValueError("mask_ranges must be an array")

    normalized: list[tuple[int, int]] = []
    for raw_range in raw_ranges:
        if (
            not isinstance(raw_range, list)
            or len(raw_range) != 2
            or not isinstance(raw_range[0], int)
            or not isinstance(raw_range[1], int)
        ):
            raise ValueError(f"invalid mask range: {raw_range!r}")
        start, end = raw_range
        if start < 0 or end > text_length or start >= end:
            raise ValueError(f"mask range out of bounds: {raw_range!r}")
        normalized.append((start, end))

    normalized.sort()
    previous_end = -1
    for start, end in normalized:
        if start < previous_end:
            raise ValueError("mask ranges must not overlap")
        previous_end = end
    return normalized


def _render_body(text: str, ranges: list[tuple[int, int]]) -> str:
    chars = list(text)
    for start, end in ranges:
        for index in range(start, end):
            chars[index] = "-"
    return "".join(chars)


def render_output(source_text: str, plan: dict[str, Any]) -> str:
    records = _records_by_id(source_text)
    lines: list[str] = []
    used_ids: set[str] = set()

    for raw_clip in plan["clips"]:
        if not isinstance(raw_clip, dict):
            raise ValueError("each clip must be an object")
        title = raw_clip.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("clip.title must be a non-empty string")
        items = raw_clip.get("items")
        if not isinstance(items, list) or not items:
            raise ValueError("clip.items must be a non-empty array")

        if lines:
            lines.append("")
        lines.append(f"#{title.strip()}")

        for raw_item in items:
            if not isinstance(raw_item, dict):
                raise ValueError("clip item must be an object")
            line_id = raw_item.get("line_id")
            if not isinstance(line_id, str) or line_id not in records:
                raise ValueError(f"unknown line_id: {line_id!r}")
            if line_id in used_ids:
                raise ValueError(f"duplicate line_id: {line_id}")
            used_ids.add(line_id)

            record = records[line_id]
            ranges = _normalize_ranges(raw_item.get("mask_ranges", []), len(record.text))
            body = _render_body(record.text, ranges)
            lines.append(f"{record.timestamp} {body}")

    return "\n".join(lines) + "\n"


def validate_output(source_text: str, output_text: str) -> None:
    source_lookup = _source_lookup_by_timestamp(source_text)
    for raw_line in output_text.splitlines():
        if not raw_line:
            continue
        if raw_line.startswith("#"):
            if raw_line == "#":
                raise ValueError("topic heading must not be empty")
            continue
        match = TIMESTAMP_LINE_RE.match(raw_line)
        if not match:
            raise ValueError(f"invalid output line: {raw_line!r}")

        timestamp = match.group("timestamp")
        body = match.group("text")
        source_bodies = source_lookup.get(timestamp, [])
        if not source_bodies:
            raise ValueError(f"timestamp not found in source: {timestamp}")

        same_length_sources = [source_body for source_body in source_bodies if len(source_body) == len(body)]
        if not same_length_sources:
            raise ValueError(f"body length differs from source for timestamp: {timestamp}")

        first_change: tuple[int, str, str] | None = None
        for source_body in same_length_sources:
            mismatch = _first_unmasked_mismatch(source_body, body)
            if mismatch is None:
                break
            if first_change is None:
                first_change = mismatch
        else:
            assert first_change is not None
            index, source_char, output_char = first_change
            raise ValueError(
                f"changed source character at {timestamp} body index {index}: "
                f"{source_char!r} -> {output_char!r}"
            )


def _source_lookup_by_timestamp(source_text: str) -> dict[str, list[str]]:
    lookup: dict[str, list[str]] = {}
    for record in parse_transcript(source_text):
        lookup.setdefault(record.timestamp, []).append(record.text)
    return lookup


def _first_unmasked_mismatch(source_body: str, output_body: str) -> tuple[int, str, str] | None:
    for index, (source_char, output_char) in enumerate(zip(source_body, output_body)):
        if output_char == "-":
            continue
        if output_char != source_char:
            return index, source_char, output_char
    return None


def _records_as_json(records: list[TranscriptLine]) -> str:
    payload = []
    for record in records:
        item = asdict(record)
        item["mask_candidates"] = [asdict(candidate) for candidate in detect_fillers(record.text)]
        payload.append(item)
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    parse_parser = subparsers.add_parser("parse", help="Parse transcript and print line records.")
    parse_parser.add_argument("input", type=Path)

    render_parser = subparsers.add_parser("render", help="Render final output from transcript and plan.")
    render_parser.add_argument("input", type=Path)
    render_parser.add_argument("plan", type=Path)

    validate_parser = subparsers.add_parser("validate", help="Validate output against source transcript.")
    validate_parser.add_argument("input", type=Path)
    validate_parser.add_argument("output", type=Path)

    args = parser.parse_args(argv)

    try:
        if args.command == "parse":
            source_text = args.input.read_text(encoding="utf-8")
            print(_records_as_json(parse_transcript(source_text)), end="")
        elif args.command == "render":
            source_text = args.input.read_text(encoding="utf-8")
            plan = load_plan(args.plan.read_text(encoding="utf-8"))
            print(render_output(source_text, plan), end="")
        elif args.command == "validate":
            source_text = args.input.read_text(encoding="utf-8")
            output_text = args.output.read_text(encoding="utf-8")
            validate_output(source_text, output_text)
            print("ok")
        else:
            raise ValueError(f"unknown command: {args.command}")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

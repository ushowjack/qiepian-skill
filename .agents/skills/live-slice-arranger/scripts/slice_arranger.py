#!/usr/bin/env python3
"""将带时间戳的直播转写稿编排为可校验的短视频切片文本。"""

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
GENERIC_TITLE_RE = re.compile(r"^(主题名?|片段|切片|观点|重点|总结)[一二三四五六七八九十\d]*$")
MIN_SOURCE_LINES_FOR_COVERAGE_GATE = 10
MIN_NORMALIZED_BODY_LENGTH_FOR_DUPLICATE_GATE = 8
DEFAULT_MAX_LINES_PER_CLIP = 8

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


@dataclass(frozen=True)
class OutputItem:
    title: str
    timestamp: str
    body: str
    source_body: str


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


def load_extra_fillers(paths: list[Path]) -> tuple[str, ...]:
    terms: list[str] = []
    for path in paths:
        if not path.exists():
            raise ValueError(f"filler file not found: {path}")
        terms.extend(_extract_filler_terms(path.read_text(encoding="utf-8"), path))
    return tuple(dict.fromkeys(term for term in terms if term))


def _extract_filler_terms(raw_text: str, path: Path) -> list[str]:
    terms: list[str] = []
    plain_text = path.suffix.lower() in {".txt", ".list"}
    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("```") or line.startswith("//"):
            continue

        term = ""
        bullet_match = re.match(r"^[-*+]\s+(.+)$", line)
        if bullet_match:
            term = bullet_match.group(1).strip()
        elif plain_text:
            term = line

        term = term.split("#", 1)[0].strip()
        if term:
            terms.append(term)
    return terms


def _filler_entries(extra_terms: tuple[str, ...] = ()) -> list[tuple[str, str]]:
    terms: list[tuple[str, str]] = []
    for kind, values in FILLERS.items():
        for value in values:
            terms.append((value, kind))
    for value in extra_terms:
        terms.append((value, "custom_filler"))
    terms.sort(key=lambda item: len(item[0]), reverse=True)
    return terms


def detect_fillers(text: str, extra_terms: tuple[str, ...] = ()) -> list[MaskCandidate]:
    terms = _filler_entries(extra_terms)

    occupied = [False] * len(text)
    candidates: list[MaskCandidate] = []
    for term, kind in terms:
        start = 0
        while True:
            index = text.find(term, start)
            if index == -1:
                break
            end = index + len(term)
            if not any(occupied[index:end]) and _is_detectable_filler_occurrence(text, index, end, term, kind):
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


def validate_plan(plan: dict[str, Any]) -> None:
    title_counts: dict[str, int] = {}
    group_counts: dict[str, int] = {}
    for index, raw_clip in enumerate(plan["clips"], start=1):
        if not isinstance(raw_clip, dict):
            raise ValueError("each clip must be an object")
        title = raw_clip.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f"clip {index}.title must be a non-empty string")
        takeaway = raw_clip.get("takeaway")
        if not isinstance(takeaway, str) or not takeaway.strip():
            raise ValueError(f"clip {index}.takeaway must be a non-empty string")
        selection_reason = raw_clip.get("selection_reason")
        if not isinstance(selection_reason, str) or not selection_reason.strip():
            raise ValueError(f"clip {index}.selection_reason must be a non-empty string")

        normalized_title = title.strip()
        title_counts[normalized_title] = title_counts.get(normalized_title, 0) + 1
        repeat_group = raw_clip.get("repeat_group")
        if isinstance(repeat_group, str) and repeat_group.strip():
            group = repeat_group.strip()
            group_counts[group] = group_counts.get(group, 0) + 1

    for index, raw_clip in enumerate(plan["clips"], start=1):
        title = raw_clip["title"].strip()
        repeat_group = raw_clip.get("repeat_group")
        repeated_title = title_counts.get(title, 0) > 1
        repeated_group = isinstance(repeat_group, str) and group_counts.get(repeat_group.strip(), 0) > 1
        if repeated_title or repeated_group:
            repeat_reason = raw_clip.get("repeat_reason")
            if not isinstance(repeat_reason, str) or not repeat_reason.strip():
                raise ValueError(f"clip {index}.repeat_reason is required for repeated themes")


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
    validate_plan(plan)
    records = _records_by_id(source_text)
    lines: list[str] = []
    used_ids: set[str] = set()

    for raw_clip in plan["clips"]:
        if not isinstance(raw_clip, dict):
            raise ValueError("each clip must be an object")
        title = raw_clip["title"]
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


def validate_output(
    source_text: str,
    output_text: str,
    *,
    extra_fillers: tuple[str, ...] = (),
    max_clips: int = 15,
    max_lines_per_clip: int = DEFAULT_MAX_LINES_PER_CLIP,
    max_line_coverage: float = 0.8,
    max_soft_fillers: int = 8,
    max_soft_filler_ratio: float = 0.03,
) -> None:
    records = parse_transcript(source_text)
    source_lookup = _source_lookup_by_timestamp(source_text)
    clips: list[tuple[str, list[OutputItem]]] = []
    current_title: str | None = None
    current_items: list[OutputItem] = []
    used_timestamps: set[str] = set()

    for raw_line in output_text.splitlines():
        if not raw_line:
            continue
        if raw_line.startswith("#"):
            if raw_line == "#":
                raise ValueError("topic heading must not be empty")
            current_title = raw_line[1:].strip()
            if not current_title:
                raise ValueError("topic heading must not be empty")
            if GENERIC_TITLE_RE.fullmatch(current_title):
                raise ValueError(f"generic topic heading is not allowed: {raw_line!r}")
            current_items = []
            clips.append((current_title, current_items))
            continue
        match = TIMESTAMP_LINE_RE.match(raw_line)
        if not match:
            raise ValueError(f"invalid output line: {raw_line!r}")
        if current_title is None:
            raise ValueError("output line appears before the first topic heading")

        timestamp = match.group("timestamp")
        body = match.group("text")
        if timestamp in used_timestamps:
            raise ValueError(f"duplicate timestamp line in output: {timestamp}")
        used_timestamps.add(timestamp)

        source_body = _matching_source_body(source_lookup, timestamp, body)
        current_items.append(OutputItem(current_title, timestamp, body, source_body))

    if not clips:
        raise ValueError("output contains no topic headings")

    selected_items = [item for _, items in clips for item in items]
    if not selected_items:
        raise ValueError("output contains no timestamp lines")
    if len(clips) > max_clips:
        raise ValueError(f"too many clips: {len(clips)} > {max_clips}")
    for title, items in clips:
        if len(items) > max_lines_per_clip:
            raise ValueError(f"too many lines in clip {title!r}: {len(items)} > {max_lines_per_clip}")
    if any(not items for _, items in clips):
        empty_titles = ", ".join(title for title, items in clips if not items)
        raise ValueError(f"topic heading has no timestamp lines: {empty_titles}")

    if len(records) >= MIN_SOURCE_LINES_FOR_COVERAGE_GATE:
        coverage = len(selected_items) / len(records)
        if coverage > max_line_coverage:
            raise ValueError(f"selected too many source lines: coverage {coverage:.0%} > {max_line_coverage:.0%}")

    _validate_filler_residue(
        selected_items,
        extra_fillers=extra_fillers,
        max_soft_fillers=max_soft_fillers,
        max_soft_filler_ratio=max_soft_filler_ratio,
    )
    _validate_duplicate_sentences(selected_items, extra_fillers=extra_fillers)


def _matching_source_body(source_lookup: dict[str, list[str]], timestamp: str, body: str) -> str:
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
            return source_body
        if first_change is None:
            first_change = mismatch

    assert first_change is not None
    index, source_char, output_char = first_change
    raise ValueError(
        f"changed source character at {timestamp} body index {index}: "
        f"{source_char!r} -> {output_char!r}"
    )


def _visible_body(body: str) -> str:
    return body.replace("-", "")


def _validate_filler_residue(
    items: list[OutputItem],
    *,
    extra_fillers: tuple[str, ...],
    max_soft_fillers: int,
    max_soft_filler_ratio: float,
) -> None:
    blocking_kinds = {"hard_filler", "repeat_filler", "custom_filler"}
    soft_count = 0
    visible_length = 0
    for item in items:
        visible = _visible_body(item.body)
        visible_length += len(visible)
        for term, kind in _filler_entries(extra_fillers):
            occurrences = _count_occurrences(visible, term, kind)
            if not occurrences:
                continue
            if kind in blocking_kinds:
                raise ValueError(f"unmasked {kind} {term!r} remains at {item.timestamp}")
            if kind == "soft_filler":
                soft_count += occurrences

    if visible_length and soft_count > max_soft_fillers:
        ratio = soft_count / visible_length
        if ratio > max_soft_filler_ratio:
            raise ValueError(
                f"too many unmasked soft fillers: {soft_count} terms, ratio {ratio:.1%} > {max_soft_filler_ratio:.1%}"
            )


def _validate_duplicate_sentences(items: list[OutputItem], *, extra_fillers: tuple[str, ...]) -> None:
    seen: dict[str, OutputItem] = {}
    for item in items:
        normalized = _normalize_for_duplicate_gate(_visible_body(item.body), extra_fillers)
        if len(normalized) < MIN_NORMALIZED_BODY_LENGTH_FOR_DUPLICATE_GATE:
            continue
        previous = seen.get(normalized)
        if previous is not None:
            raise ValueError(
                f"repeated sentence-level body at {previous.timestamp} and {item.timestamp}; "
                "repeat the theme only when the selected sentence adds a new angle"
            )
        seen[normalized] = item


def _normalize_for_duplicate_gate(text: str, extra_fillers: tuple[str, ...]) -> str:
    normalized = text
    for term, _kind in _filler_entries(extra_fillers):
        normalized = normalized.replace(term, "")
    return re.sub(r"[^\w\u4e00-\u9fff]+", "", normalized)


def _count_occurrences(text: str, term: str, kind: str | None = None) -> int:
    if not term:
        return 0
    count = 0
    start = 0
    while True:
        index = text.find(term, start)
        if index == -1:
            return count
        end = index + len(term)
        if _is_detectable_filler_occurrence(text, index, end, term, kind):
            count += 1
        start = index + len(term)


def _is_detectable_filler_occurrence(text: str, start: int, end: int, term: str, kind: str | None) -> bool:
    if term != "额":
        return True

    previous_char = text[start - 1] if start > 0 else ""
    next_char = text[end] if end < len(text) else ""
    return not _is_word_char(previous_char) and not _is_word_char(next_char)


def _is_word_char(char: str) -> bool:
    return bool(char) and (char.isalnum() or "\u4e00" <= char <= "\u9fff")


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


def _records_as_json(records: list[TranscriptLine], extra_terms: tuple[str, ...] = ()) -> str:
    payload = []
    for record in records:
        item = asdict(record)
        item["mask_candidates"] = [asdict(candidate) for candidate in detect_fillers(record.text, extra_terms)]
        payload.append(item)
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    parse_parser = subparsers.add_parser("parse", help="解析转写稿并打印行记录。")
    parse_parser.add_argument("input", type=Path)
    parse_parser.add_argument("--filler-file", action="append", type=Path, default=[])

    render_parser = subparsers.add_parser("render", help="根据转写稿和计划渲染最终输出。")
    render_parser.add_argument("input", type=Path)
    render_parser.add_argument("plan", type=Path)

    validate_parser = subparsers.add_parser("validate", help="根据源转写稿校验输出。")
    validate_parser.add_argument("input", type=Path)
    validate_parser.add_argument("output", type=Path)
    validate_parser.add_argument("--filler-file", action="append", type=Path, default=[])
    validate_parser.add_argument("--max-clips", type=int, default=15)
    validate_parser.add_argument("--max-lines-per-clip", type=int, default=DEFAULT_MAX_LINES_PER_CLIP)
    validate_parser.add_argument("--max-line-coverage", type=float, default=0.8)
    validate_parser.add_argument("--max-soft-fillers", type=int, default=8)
    validate_parser.add_argument("--max-soft-filler-ratio", type=float, default=0.03)

    args = parser.parse_args(argv)

    try:
        if args.command == "parse":
            source_text = args.input.read_text(encoding="utf-8")
            extra_fillers = load_extra_fillers(args.filler_file)
            print(_records_as_json(parse_transcript(source_text), extra_fillers), end="")
        elif args.command == "render":
            source_text = args.input.read_text(encoding="utf-8")
            plan = load_plan(args.plan.read_text(encoding="utf-8"))
            print(render_output(source_text, plan), end="")
        elif args.command == "validate":
            source_text = args.input.read_text(encoding="utf-8")
            output_text = args.output.read_text(encoding="utf-8")
            extra_fillers = load_extra_fillers(args.filler_file)
            validate_output(
                source_text,
                output_text,
                extra_fillers=extra_fillers,
                max_clips=args.max_clips,
                max_lines_per_clip=args.max_lines_per_clip,
                max_line_coverage=args.max_line_coverage,
                max_soft_fillers=args.max_soft_fillers,
                max_soft_filler_ratio=args.max_soft_filler_ratio,
            )
            print("ok")
        else:
            raise ValueError(f"unknown command: {args.command}")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Live Slice Arranger Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a transcript-first live slicing workflow where the model makes editorial decisions and deterministic Python tooling renders and validates exact masked output.

**Architecture:** This repository is already a Codex skill package, so implementation stays at the repo root instead of nesting under `.agents/skills/`. Add a focused transcript tool in `scripts/slice_arranger.py`, keep existing ffmpeg command generation in `scripts/build_ffmpeg_commands.py`, and update root skill references so transcript slice plans can later feed media cutting manifests.

**Tech Stack:** Python 3 standard library, `unittest`, JSON, Markdown skill references.

---

## File Structure

- Create `scripts/slice_arranger.py`: transcript parser, filler candidate detector, plan renderer, output validator, and CLI subcommands.
- Create `tests/test_slice_arranger.py`: unit tests for parser, filler matching, rendering, validation, and CLI-safe behavior.
- Create `tests/fixtures/live-slice-basic-input.txt`: minimal timestamped transcript fixture.
- Create `tests/fixtures/live-slice-basic-plan.json`: model-plan fixture.
- Create `tests/fixtures/live-slice-basic-expected.txt`: expected final output fixture.
- Create `references/input-template.md`: copyable usage template for style brief plus transcript.
- Create `references/plan-schema.md`: JSON plan contract for the model.
- Create `references/output-contract.md`: final batch output and hard constraints.
- Create `references/style-guide.md`: short-video rhythm guidance.
- Create `references/filler-dictionary.md`: maintainable filler dictionary.
- Modify `SKILL.md`: add the live-slice-arranger workflow while preserving existing ffmpeg/manifest behavior.
- Keep `scripts/build_ffmpeg_commands.py` unchanged in this plan.
- Keep `references/clip-manifest.md` and `references/ffmpeg-patterns.md` unchanged unless later integration work needs media export changes.

## Task 1: Add Parser and Filler Detection Tests

**Files:**
- Create: `tests/test_slice_arranger.py`
- Create: `tests/fixtures/live-slice-basic-input.txt`
- Create: `tests/fixtures/live-slice-basic-plan.json`
- Create: `tests/fixtures/live-slice-basic-expected.txt`
- Create: `scripts/slice_arranger.py`

- [ ] **Step 1: Create fixture directory and basic input fixture**

Create `tests/fixtures/live-slice-basic-input.txt`:

```text
00:14.580 - 00:26.900 嗯我觉得这个地方其实特别关键
00:30.000 - 00:38.400 然后大家可以看到这个问题不是流量问题
00:41.200 - 00:52.600 这个不是技巧问题是判断力问题对吧
```

- [ ] **Step 2: Create model plan fixture**

Create `tests/fixtures/live-slice-basic-plan.json`:

```json
{
  "clips": [
    {
      "title": "判断力才是差距",
      "items": [
        {
          "line_id": "L000003",
          "role": "hook",
          "mask_ranges": [[0, 2], [14, 16]]
        },
        {
          "line_id": "L000001",
          "role": "support",
          "mask_ranges": [[0, 1], [8, 10]]
        }
      ]
    }
  ]
}
```

- [ ] **Step 3: Create expected output fixture**

Create `tests/fixtures/live-slice-basic-expected.txt`:

```text
#判断力才是差距
00:41.200 - 00:52.600 --不是技巧问题是判断力问题--
00:14.580 - 00:26.900 -我觉得这个地方--特别关键
```

- [ ] **Step 4: Write failing parser and filler tests**

Create `tests/test_slice_arranger.py`:

```python
from pathlib import Path
import json
import unittest

from scripts.slice_arranger import (
    detect_fillers,
    load_plan,
    parse_transcript,
    render_output,
    validate_output,
)


FIXTURES = Path(__file__).parent / "fixtures"


class SliceArrangerTests(unittest.TestCase):
    def test_parse_transcript_assigns_stable_ids_and_preserves_text(self):
        text = (FIXTURES / "live-slice-basic-input.txt").read_text(encoding="utf-8")

        records = parse_transcript(text)

        self.assertEqual([record.line_id for record in records], ["L000001", "L000002", "L000003"])
        self.assertEqual(records[0].timestamp, "00:14.580 - 00:26.900")
        self.assertEqual(records[0].text, "嗯我觉得这个地方其实特别关键")
        self.assertEqual(records[2].text, "这个不是技巧问题是判断力问题对吧")

    def test_detect_fillers_uses_longest_first_candidates(self):
        text = "嗯嗯就是说然后这个问题对吧"
        candidates = detect_fillers(text)

        self.assertEqual(
            [(candidate.start, candidate.end, candidate.text, candidate.kind) for candidate in candidates],
            [
                (0, 2, "嗯嗯", "hard_filler"),
                (2, 5, "就是说", "hard_filler"),
                (5, 7, "然后", "soft_filler"),
                (7, 9, "这个", "soft_filler"),
                (11, 13, "对吧", "hard_filler"),
            ],
        )
```

- [ ] **Step 5: Add an importable placeholder module**

Create `scripts/slice_arranger.py`:

```python
#!/usr/bin/env python3
"""Arrange timestamped live transcripts into validated short-video slice text."""

from __future__ import annotations

from dataclasses import dataclass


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
    raise NotImplementedError


def detect_fillers(text: str) -> list[MaskCandidate]:
    raise NotImplementedError


def load_plan(raw_json: str) -> dict:
    raise NotImplementedError


def render_output(source_text: str, plan: dict) -> str:
    raise NotImplementedError


def validate_output(source_text: str, output_text: str) -> None:
    raise NotImplementedError
```

- [ ] **Step 6: Run tests and verify parser/filler tests fail for missing implementation**

Run:

```bash
python3 -m unittest tests.test_slice_arranger -v
```

Expected: tests import successfully, then fail with `NotImplementedError`.

- [ ] **Step 7: Commit Task 1**

```bash
git add scripts/slice_arranger.py tests/test_slice_arranger.py tests/fixtures/live-slice-basic-input.txt tests/fixtures/live-slice-basic-plan.json tests/fixtures/live-slice-basic-expected.txt
git commit -m "test: define live slice parser fixtures"
```

## Task 2: Implement Parser and Deterministic Filler Matching

**Files:**
- Modify: `scripts/slice_arranger.py`
- Modify: `tests/test_slice_arranger.py`

- [ ] **Step 1: Implement parser and filler matching**

Replace `scripts/slice_arranger.py` with:

```python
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
    raise NotImplementedError


def render_output(source_text: str, plan: dict[str, Any]) -> str:
    raise NotImplementedError


def validate_output(source_text: str, output_text: str) -> None:
    raise NotImplementedError
```

- [ ] **Step 2: Run parser/filler tests**

Run:

```bash
python3 -m unittest tests.test_slice_arranger.SliceArrangerTests.test_parse_transcript_assigns_stable_ids_and_preserves_text tests.test_slice_arranger.SliceArrangerTests.test_detect_fillers_uses_longest_first_candidates -v
```

Expected: both tests pass.

- [ ] **Step 3: Add parse error test**

Append to `SliceArrangerTests` in `tests/test_slice_arranger.py`:

```python
    def test_parse_transcript_rejects_unparseable_lines(self):
        with self.assertRaisesRegex(ValueError, "invalid timestamp line"):
            parse_transcript("这不是时间戳行")
```

- [ ] **Step 4: Run all tests and verify remaining render tests are not present yet**

Run:

```bash
python3 -m unittest tests.test_slice_arranger -v
```

Expected: all current tests pass.

- [ ] **Step 5: Commit Task 2**

```bash
git add scripts/slice_arranger.py tests/test_slice_arranger.py
git commit -m "feat: parse transcripts and detect fillers"
```

## Task 3: Implement Plan Loading and Rendering

**Files:**
- Modify: `scripts/slice_arranger.py`
- Modify: `tests/test_slice_arranger.py`

- [ ] **Step 1: Add rendering test**

Append to `SliceArrangerTests`:

```python
    def test_render_output_reorders_lines_and_masks_by_ranges(self):
        source = (FIXTURES / "live-slice-basic-input.txt").read_text(encoding="utf-8")
        plan = load_plan((FIXTURES / "live-slice-basic-plan.json").read_text(encoding="utf-8"))
        expected = (FIXTURES / "live-slice-basic-expected.txt").read_text(encoding="utf-8")

        output = render_output(source, plan)

        self.assertEqual(output, expected)
```

- [ ] **Step 2: Run rendering test and verify it fails**

Run:

```bash
python3 -m unittest tests.test_slice_arranger.SliceArrangerTests.test_render_output_reorders_lines_and_masks_by_ranges -v
```

Expected: FAIL with `NotImplementedError`.

- [ ] **Step 3: Implement plan loading and rendering helpers**

Append these functions to `scripts/slice_arranger.py`, replacing existing `load_plan` and `render_output` stubs:

```python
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
```

- [ ] **Step 4: Run rendering test**

Run:

```bash
python3 -m unittest tests.test_slice_arranger.SliceArrangerTests.test_render_output_reorders_lines_and_masks_by_ranges -v
```

Expected: PASS.

- [ ] **Step 5: Run all tests**

Run:

```bash
python3 -m unittest tests.test_slice_arranger -v
```

Expected: all tests pass.

- [ ] **Step 6: Commit Task 3**

```bash
git add scripts/slice_arranger.py tests/test_slice_arranger.py
git commit -m "feat: render slice plans from source transcripts"
```

## Task 4: Implement Output Validation and CLI

**Files:**
- Modify: `scripts/slice_arranger.py`
- Modify: `tests/test_slice_arranger.py`

- [ ] **Step 1: Add validator tests**

Append to `SliceArrangerTests`:

```python
    def test_validate_output_accepts_rendered_output(self):
        source = (FIXTURES / "live-slice-basic-input.txt").read_text(encoding="utf-8")
        output = (FIXTURES / "live-slice-basic-expected.txt").read_text(encoding="utf-8")

        validate_output(source, output)

    def test_validate_output_rejects_unicode_dash_in_body(self):
        source = (FIXTURES / "live-slice-basic-input.txt").read_text(encoding="utf-8")
        output = (FIXTURES / "live-slice-basic-expected.txt").read_text(encoding="utf-8")
        bad_output = output.replace("--不是", "—-不是", 1)

        with self.assertRaisesRegex(ValueError, "changed source character"):
            validate_output(source, bad_output)

    def test_validate_output_rejects_rewritten_body_character(self):
        source = (FIXTURES / "live-slice-basic-input.txt").read_text(encoding="utf-8")
        output = (FIXTURES / "live-slice-basic-expected.txt").read_text(encoding="utf-8")
        bad_output = output.replace("是判断力问题", "是判斷力问题", 1)

        with self.assertRaisesRegex(ValueError, "changed source character"):
            validate_output(source, bad_output)

    def test_validate_output_rejects_changed_body_length(self):
        source = (FIXTURES / "live-slice-basic-input.txt").read_text(encoding="utf-8")
        output = (FIXTURES / "live-slice-basic-expected.txt").read_text(encoding="utf-8")
        bad_output = output.replace("特别关键", "特别关键啊", 1)

        with self.assertRaisesRegex(ValueError, "body length"):
            validate_output(source, bad_output)
```

- [ ] **Step 2: Run validator tests and verify failure**

Run:

```bash
python3 -m unittest tests.test_slice_arranger.SliceArrangerTests.test_validate_output_accepts_rendered_output tests.test_slice_arranger.SliceArrangerTests.test_validate_output_rejects_unicode_dash_in_body tests.test_slice_arranger.SliceArrangerTests.test_validate_output_rejects_rewritten_body_character tests.test_slice_arranger.SliceArrangerTests.test_validate_output_rejects_changed_body_length -v
```

Expected: FAIL with `NotImplementedError`.

- [ ] **Step 3: Implement validator and CLI**

Append or replace the remaining lower part of `scripts/slice_arranger.py` with:

```python
def _source_lookup_by_timestamp(source_text: str) -> dict[str, list[str]]:
    lookup: dict[str, list[str]] = {}
    for record in parse_transcript(source_text):
        lookup.setdefault(record.timestamp, []).append(record.text)
    return lookup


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

        matched_source = None
        for source_body in source_bodies:
            if len(source_body) == len(body):
                matched_source = source_body
                break
        if matched_source is None:
            raise ValueError(f"body length differs from source for timestamp: {timestamp}")

        for index, (source_char, output_char) in enumerate(zip(matched_source, body)):
            if output_char == "-":
                continue
            if output_char != source_char:
                raise ValueError(
                    f"changed source character at {timestamp} body index {index}: "
                    f"{source_char!r} -> {output_char!r}"
                )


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
```

- [ ] **Step 4: Run validator tests**

Run:

```bash
python3 -m unittest tests.test_slice_arranger -v
```

Expected: all tests pass.

- [ ] **Step 5: Manually verify CLI render and validate**

Run:

```bash
python3 scripts/slice_arranger.py render tests/fixtures/live-slice-basic-input.txt tests/fixtures/live-slice-basic-plan.json
```

Expected output exactly:

```text
#判断力才是差距
00:41.200 - 00:52.600 --不是技巧问题是判断力问题--
00:14.580 - 00:26.900 -我觉得这个地方--特别关键
```

Run:

```bash
python3 scripts/slice_arranger.py render tests/fixtures/live-slice-basic-input.txt tests/fixtures/live-slice-basic-plan.json > /tmp/live-slice-output.txt
python3 scripts/slice_arranger.py validate tests/fixtures/live-slice-basic-input.txt /tmp/live-slice-output.txt
```

Expected output:

```text
ok
```

- [ ] **Step 6: Commit Task 4**

```bash
git add scripts/slice_arranger.py tests/test_slice_arranger.py
git commit -m "feat: validate rendered slice output"
```

## Task 5: Add Skill References and Update Root Skill Workflow

**Files:**
- Create: `references/input-template.md`
- Create: `references/plan-schema.md`
- Create: `references/output-contract.md`
- Create: `references/style-guide.md`
- Create: `references/filler-dictionary.md`
- Create: `assets/sample-transcript.md`
- Create: `assets/good-examples.md`
- Create: `assets/bad-examples.md`
- Modify: `SKILL.md`

- [ ] **Step 1: Add input template**

Create `references/input-template.md`:

```markdown
# Live Slice Input Template

Use this shape when asking the skill to arrange a livestream transcript.

```text
切片风格要求：
[Describe the target rhythm, platform, duration, and editorial preference.]

直播稿：
[Paste timestamped lines in START - END TEXT format.]
```

The transcript body is source text. The final output may only mask body characters with ASCII `-`.
```

- [ ] **Step 2: Add plan schema reference**

Create `references/plan-schema.md`:

```markdown
# Slice Plan Schema

The model must output a JSON plan before final rendering.

```json
{
  "clips": [
    {
      "title": "主题名",
      "items": [
        {
          "line_id": "L000001",
          "role": "hook",
          "mask_ranges": [[0, 1]]
        }
      ]
    }
  ]
}
```

- `line_id` must come from `scripts/slice_arranger.py parse`.
- `mask_ranges` are body offsets, zero-based and left-closed/right-open: `[start, end)`.
- The model must not write final transcript lines by hand.
```

- [ ] **Step 3: Add output contract**

Create `references/output-contract.md`:

```markdown
# Slice Output Contract

Final output must contain only topic headings and selected timestamp lines.

```text
#主题名
00:14.580 - 00:26.900 -我觉得这个地方--特别关键
```

Hard rules:

- Timestamp text must be copied exactly.
- Body length must equal the source body length.
- Body edits are limited to replacing source characters with ASCII `-`.
- No insertion, deletion, movement, punctuation normalization, or width conversion.
- Unicode dash characters such as `–`, `—`, `−`, and `－` are forbidden.
- If uncertain, preserve the source character.
```

- [ ] **Step 4: Add style guide**

Create `references/style-guide.md`:

```markdown
# Live Slice Style Guide

Default short-video rhythm:

1. Lead with a strong claim, conflict, or useful conclusion.
2. Put interaction, context, or audience questions after the hook.
3. Keep examples only when they sharpen the point.
4. End with a clear opinion, decision rule, or memorable line.

Do not invent transitions. Reorder whole timestamp lines only.
```

- [ ] **Step 5: Add filler dictionary reference**

Create `references/filler-dictionary.md`:

```markdown
# Filler Dictionary

`hard_filler` terms are strong mask candidates:

- 嗯
- 啊
- 呃
- 额
- 呃呃
- 嗯嗯
- 对吧
- 是吧
- 你知道吧
- 就是说
- 怎么说呢

`soft_filler` terms are weak candidates:

- 然后
- 其实
- 所以说
- 那么
- 这个
- 那个
- 我觉得
- 大家可以看到
- 我跟你讲

`repeat_filler` terms are repetition candidates:

- 对对对
- 是是是
- 好好好
- 来来来
```

- [ ] **Step 6: Add example assets**

Create `assets/sample-transcript.md`:

```markdown
# Sample Transcript

```text
00:14.580 - 00:26.900 嗯我觉得这个地方其实特别关键
00:30.000 - 00:38.400 然后大家可以看到这个问题不是流量问题
00:41.200 - 00:52.600 这个不是技巧问题是判断力问题对吧
```
```

Create `assets/good-examples.md`:

```markdown
# Good Examples

```text
#判断力才是差距
00:41.200 - 00:52.600 --不是技巧问题是判断力问题--
00:14.580 - 00:26.900 -我觉得这个地方--特别关键
```
```

Create `assets/bad-examples.md`:

```markdown
# Bad Examples

Do not rewrite:

```text
#判断力才是差距
00:41.200 - 00:52.600 判断力比技巧更重要
```

The line above is invalid because it invents a rewritten sentence instead of masking source characters.
```

- [ ] **Step 7: Update root `SKILL.md`**

Modify `SKILL.md` so the workflow has a transcript planning phase before ffmpeg export:

```markdown
## Live Transcript Slice Arrangement

Use this mode when the user provides timestamped livestream, interview, or oral transcript text and wants short-video slice scripts.

1. Read `references/input-template.md`, `references/plan-schema.md`, `references/output-contract.md`, `references/style-guide.md`, and `references/filler-dictionary.md`.
2. Parse the transcript with `python3 scripts/slice_arranger.py parse <input.txt>`.
3. Use the parsed line records and filler candidates to create a JSON plan. The plan chooses whole lines, topic headings, output order, and mask ranges.
4. Render final output with `python3 scripts/slice_arranger.py render <input.txt> <plan.json>`.
5. Validate final output with `python3 scripts/slice_arranger.py validate <input.txt> <output.txt>`.
6. Return only validated batch output unless validation fails.

Never hand-write final masked transcript lines. Let the script render from the original input.
```

Keep the existing `Command Generation`, `Defaults`, and ffmpeg references after this new section.

- [ ] **Step 8: Run tests**

Run:

```bash
python3 -m unittest tests.test_slice_arranger -v
```

Expected: all tests pass.

- [ ] **Step 9: Commit Task 5**

```bash
git add SKILL.md references/input-template.md references/plan-schema.md references/output-contract.md references/style-guide.md references/filler-dictionary.md assets/sample-transcript.md assets/good-examples.md assets/bad-examples.md
git commit -m "docs: add live slice skill references"
```

## Task 6: End-to-End Verification and Regression Tightening

**Files:**
- Modify: `tests/test_slice_arranger.py`
- Modify: `scripts/slice_arranger.py` only if verification exposes a real bug.
- Modify: `docs/superpowers/specs/2026-07-06-live-slice-arranger-design.md` only if implementation reveals a necessary spec correction.

- [ ] **Step 1: Add CLI smoke test using subprocess**

Append to `tests/test_slice_arranger.py`:

```python
import subprocess
import sys


class SliceArrangerCliTests(unittest.TestCase):
    def test_cli_render_matches_expected_fixture(self):
        input_path = FIXTURES / "live-slice-basic-input.txt"
        plan_path = FIXTURES / "live-slice-basic-plan.json"
        expected = (FIXTURES / "live-slice-basic-expected.txt").read_text(encoding="utf-8")

        completed = subprocess.run(
            [sys.executable, "scripts/slice_arranger.py", "render", str(input_path), str(plan_path)],
            check=True,
            text=True,
            capture_output=True,
        )

        self.assertEqual(completed.stdout, expected)

    def test_cli_validate_accepts_expected_fixture(self):
        input_path = FIXTURES / "live-slice-basic-input.txt"
        output_path = FIXTURES / "live-slice-basic-expected.txt"

        completed = subprocess.run(
            [sys.executable, "scripts/slice_arranger.py", "validate", str(input_path), str(output_path)],
            check=True,
            text=True,
            capture_output=True,
        )

        self.assertEqual(completed.stdout, "ok\n")
```

- [ ] **Step 2: Run full unit suite**

Run:

```bash
python3 -m unittest discover -s tests -v
```

Expected: all tests pass.

- [ ] **Step 3: Run existing ffmpeg command builder smoke check**

Create `/tmp/qiepian-manifest.json`:

```json
{
  "source": "input/source.mp4",
  "output_dir": "exports/clips",
  "clips": [
    {
      "id": "clip-001",
      "start": "00:00:12.500",
      "end": "00:00:42.000"
    }
  ]
}
```

Run:

```bash
python3 scripts/build_ffmpeg_commands.py /tmp/qiepian-manifest.json
```

Expected output includes:

```text
mkdir -p exports/clips
ffmpeg -hide_banner -y -ss 00:00:12.500 -to 00:00:42.000 -i input/source.mp4 -map 0 -c copy exports/clips/clip-001.mp4
```

- [ ] **Step 4: Run live slice CLI manually**

Run:

```bash
python3 scripts/slice_arranger.py parse tests/fixtures/live-slice-basic-input.txt
python3 scripts/slice_arranger.py render tests/fixtures/live-slice-basic-input.txt tests/fixtures/live-slice-basic-plan.json > /tmp/live-slice-output.txt
python3 scripts/slice_arranger.py validate tests/fixtures/live-slice-basic-input.txt /tmp/live-slice-output.txt
```

Expected: parse prints JSON with `line_id`, `timestamp`, `text`, and `mask_candidates`; validate prints `ok`.

- [ ] **Step 5: Review git diff for accidental unrelated changes**

Run:

```bash
git status --short
git diff --stat
```

Expected: only live-slice implementation files from this plan changed.

- [ ] **Step 6: Commit Task 6**

```bash
git add tests/test_slice_arranger.py scripts/slice_arranger.py docs/superpowers/specs/2026-07-06-live-slice-arranger-design.md
git commit -m "test: verify live slice workflow end to end"
```

Only include `scripts/slice_arranger.py` or the design spec in this commit if Step 2-4 required real fixes. If no implementation files changed, commit only `tests/test_slice_arranger.py`.

## Execution Order

Implement tasks in order:

1. Parser/filler fixtures and failing tests.
2. Parser and deterministic filler matching.
3. Plan loading and renderer.
4. Validator and CLI.
5. Skill references and root `SKILL.md` workflow.
6. End-to-end verification.

This order keeps every phase testable and prevents the skill documentation from promising behavior before the deterministic tooling exists.

## Self-Review

Spec coverage:

- LLM/script responsibility split: Tasks 3-5.
- Timestamp parsing: Tasks 1-2.
- Filler dictionary and deterministic candidates: Tasks 2 and 5.
- JSON plan schema: Tasks 3 and 5.
- Rendering from source text only: Task 3.
- Strong validation: Task 4.
- Long transcript strategy: documented in the spec; implementation can remain single-file for the first version because chunk orchestration needs real usage data before coding.
- Growth mechanism: Task 5 references plus Task 6 fixtures.
- Existing ffmpeg workflow preservation: Task 6 smoke check.

No placeholders remain in this plan. The implementation intentionally uses Python standard library only.

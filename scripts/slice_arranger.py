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

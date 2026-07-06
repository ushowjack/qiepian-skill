# Live Slice Arranger Skill Design

## Goal

Build a Codex skill named `live-slice-arranger` for turning long livestream or interview transcripts into short-video slice scripts.

The skill must support creative short-video arrangement while preserving source-text safety. The model may decide themes, choose timestamp lines, reorder whole lines, and decide masking intent. It must not hand-write the final masked transcript. A deterministic script renders and validates the final output.

## Non-Goals

- Do not rewrite transcript text into smoother prose.
- Do not split a timestamp line into smaller output lines.
- Do not merge multiple timestamp lines into one output line.
- Do not fabricate facts, examples, topic names, or conclusions outside the input transcript.
- Do not rely on prompt-only compliance for character-length constraints.

## User Input

The user provides:

1. A style brief describing the target short-video rhythm.
2. A timestamped transcript.

Example:

```text
切片风格要求：
节奏强一点，把金句放前面，互动放中间，最后用观点收束。目标 60-90 秒。

直播稿：
00:14.580 - 00:26.900 嗯我觉得这个地方其实特别关键
00:30.000 - 00:38.400 然后大家可以看到这个问题不是流量问题
```

The timestamp line format is:

```text
START - END TEXT
```

The parser should accept common timestamp forms such as `00:14.580`, `00:00:14.580`, and matching start/end pairs separated by ASCII ` - `. If a line cannot be parsed safely, the skill must stop and ask the user to fix the input format.

## Final Output Contract

The final answer contains only selected slice results:

```text
#关键判断
00:14.580 - 00:26.900 -我觉得这个地方--特别关键
00:30.000 - 00:38.400 --大家可以看到这个问题不是流量问题
```

Rules:

- Topic headings begin with `#`.
- Topic headings may be model-generated summaries, but must be grounded only in the input transcript.
- Only selected timestamp lines are output.
- Unselected input lines are omitted from the final answer.
- Selected timestamp lines may be reordered as whole lines.
- Timestamp text must be copied exactly from the source line.
- The transcript body of each selected output line must have exactly the same character count as the source body.
- Inside the transcript body, the only allowed edit is replacing an original character at the same position with ASCII hyphen `-` (`0x2D`).
- No deletion, insertion, movement, punctuation normalization, width conversion, or character rewriting is allowed.
- Similar dash characters such as `–`, `—`, `−`, and `－` are forbidden.
- If the model is unsure whether to mask a character, it must preserve the original character.

## Architecture

The skill is a Codex skill plus local deterministic tooling.

```text
.agents/skills/live-slice-arranger/
  SKILL.md
  references/
    input-template.md
    output-contract.md
    plan-schema.md
    style-guide.md
    filler-dictionary.md
  assets/
    sample-transcript.md
    good-examples.md
    bad-examples.md
  scripts/
    slice_arranger.py
  tests/
    fixtures/
      basic-input.txt
      basic-plan.json
      basic-expected.txt
```

Responsibilities:

- `SKILL.md`: trigger conditions, workflow, model responsibilities, and mandatory script usage.
- `references/input-template.md`: copyable user input format.
- `references/output-contract.md`: final output constraints and validation checklist.
- `references/plan-schema.md`: JSON plan schema the model must produce.
- `references/style-guide.md`: short-video rhythm guidance.
- `references/filler-dictionary.md`: filler and low-information phrase categories.
- `assets/sample-transcript.md`: reference oral transcript shape and style, not a factual source.
- `assets/good-examples.md`: accepted examples.
- `assets/bad-examples.md`: known failure cases.
- `scripts/slice_arranger.py`: parse, detect filler candidates, render final output, validate final output.
- `tests/fixtures/`: regression fixtures for parser, renderer, and validator behavior.

## Execution Flow

```text
User transcript + style brief
        |
        v
parse transcript into line records
        |
        v
detect deterministic filler candidates
        |
        v
model creates structured slice plan
        |
        v
script renders final output from source text
        |
        v
script validates final output
        |
        v
return only validated final output
```

The model never directly writes the final transcript body. It only produces a structured plan. The script copies source text and applies masks mechanically.

## Parsed Line Model

Each parsed line receives a stable ID:

```json
{
  "line_id": "L000042",
  "timestamp": "00:14.580 - 00:26.900",
  "text": "嗯我觉得这个地方其实特别关键",
  "mask_candidates": [
    {
      "range": [0, 1],
      "text": "嗯",
      "type": "hard_filler"
    },
    {
      "range": [8, 10],
      "text": "其实",
      "type": "soft_filler"
    }
  ]
}
```

Character ranges are body-text offsets. They use zero-based, left-closed/right-open intervals: `[start, end)`.

## Model Plan Schema

The model produces JSON:

```json
{
  "clips": [
    {
      "title": "判断力才是差距",
      "items": [
        {
          "line_id": "L000042",
          "role": "hook",
          "mask_ranges": [[0, 1], [8, 10]]
        }
      ]
    }
  ]
}
```

Fields:

- `clips`: ordered short-video themes.
- `title`: topic title generated from the transcript.
- `items`: selected whole timestamp lines in output order.
- `line_id`: source line ID returned by the parser.
- `role`: optional rhythm role such as `hook`, `setup`, `interaction`, `example`, `turn`, or `closing`.
- `mask_ranges`: ranges in the source body that should be replaced with ASCII `-`.

Plan rules:

- A `line_id` must refer to an existing parsed line.
- Each selected line is included as a whole line.
- Duplicate use of the same line should be avoided unless the user explicitly asks for repeated use.
- `mask_ranges` may include deterministic candidates and model-added semantic masks.
- Model-added semantic masks must be conservative and must target low-information, off-topic, or rhythm-breaking text only.
- Ranges must not overlap after normalization.
- Ranges must stay within the source body length.

## Deterministic Filler Matching

The script generates `mask_candidates` before model planning.

Dictionary categories:

```text
hard_fillers:
嗯
啊
呃
额
呃呃
嗯嗯
对吧
是吧
你知道吧
就是说
怎么说呢

soft_fillers:
然后
其实
所以说
那么
这个
那个
我觉得
大家可以看到
我跟你讲

repeat_fillers:
对对对
是是是
好好好
来来来
```

Matching rules:

- Match only the transcript body, never the timestamp.
- Use longest-first matching.
- Keep the longest range when candidates overlap.
- `hard_fillers` are strong mask candidates.
- `soft_fillers` are weak candidates because they can carry meaning in some contexts.
- `repeat_fillers` are strong candidates when they function as repetition or hesitation.
- The model may reject any candidate by omitting its range from `mask_ranges`.

The dictionary should live in `references/filler-dictionary.md` for maintainability. The implementation may embed a parsed copy in tests or load it at runtime.

## Renderer

The renderer takes the original transcript and model plan, then generates final text:

1. Resolve each `line_id`.
2. Copy the exact source timestamp.
3. Copy the exact source body into a character list.
4. Normalize and validate `mask_ranges`.
5. Replace every character inside each mask range with ASCII `-`.
6. Emit headings and selected timestamp lines.

The renderer is the only component allowed to produce final masked transcript lines.

## Validator

Validation must fail if:

- The final output includes a timestamp line that cannot be traced to the input.
- A selected `line_id` does not exist.
- A timestamp differs from the source timestamp.
- A body length differs from the source body length.
- A non-masked character differs from the source body.
- A masked character is not ASCII `-`.
- A mask range is out of bounds.
- A mask range overlaps another after normalization.
- The output includes explanatory prose outside the required batch format.

On validation failure, the skill should ask the model to repair the plan, not manually patch the final output.

## Long Transcript Strategy

Two-hour livestream transcripts may exceed reliable single-pass planning. The skill should support chunking:

1. Parse the full transcript once and assign global `line_id` values.
2. Split parsed lines into chunks by time or line count, for example 8-12 minutes or 80-120 lines.
3. Ask the model for candidate plans per chunk.
4. Ask the model for a global merge plan using only candidate line IDs and source snippets.
5. Render and validate once from the original full transcript.

Chunk plans are intermediate artifacts and should not be returned to the user unless debugging is requested.

## Hallucination Controls

- Topic titles must be grounded in selected lines.
- The model must not use external knowledge to explain or enhance a theme.
- The model must not add setup, transitions, conclusions, or punctuation to transcript bodies.
- The final answer must contain only validated batch output.
- If input quality is too poor for safe parsing, stop and ask for corrected input.
- If no useful short-video slice can be identified, return an explicit failure message instead of forcing a weak clip.

## Growth Mechanism

The skill should grow through versioned assets, not hidden memory.

- Add new filler terms to `references/filler-dictionary.md`.
- Add good results to `assets/good-examples.md`.
- Add failures to `assets/bad-examples.md`.
- Add a fixture for every bug before changing renderer or validator behavior.
- Keep old fixtures passing to prevent regression.

Growth is explicit, reviewable, and commit-backed.

## Testing Strategy

Initial tests should cover:

- Timestamp parsing for supported formats.
- Deterministic `line_id` assignment.
- Longest-first filler matching.
- Overlap removal for filler candidates.
- Rendering masks with ASCII `-`.
- Rejecting fullwidth or Unicode dash characters.
- Rejecting body length changes.
- Rejecting changed punctuation or normalized characters.
- Rejecting unknown `line_id`.
- Rendering multi-topic output with reordered whole lines.

The first implementation can use Python standard library only.

## Acceptance Criteria

- A user can invoke the skill with a style brief and timestamped transcript.
- The model receives parsed lines and filler candidates instead of raw-only text.
- The model returns a structured plan, not final transcript prose.
- The script renders final output from original source text.
- The script validates all hard constraints before final response.
- The final response uses only the required batch format.
- Common filler phrases are detected as mask candidates by code.
- The skill includes references, assets, scripts, and regression fixtures for future growth.

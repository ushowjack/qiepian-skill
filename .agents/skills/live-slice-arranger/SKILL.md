---
name: live-slice-arranger
description: Use when arranging timestamped livestream, interview, or oral transcript text into short-video slice batches with model-selected themes, whole-line reordering, source-preserving ASCII-hyphen masking, and deterministic render/validation scripts.
---

# Live Slice Arranger

Use this skill when the user provides timestamped transcript text and wants short-video slice output.

## Core Rule

The model must not hand-write final transcript lines. It only creates a JSON plan. The bundled script renders final output from the original transcript and validates the hard constraints.

## Workflow

1. Read these references as needed:
   - `references/input-template.md` for the user input shape.
   - `references/plan-schema.md` before producing a plan.
   - `references/output-contract.md` before returning final output.
   - `references/style-guide.md` for slice rhythm.
   - `references/filler-dictionary.md` for filler categories.
2. Save the user's timestamped transcript to a text file when needed.
3. Run parse:

```bash
python3 .agents/skills/live-slice-arranger/scripts/slice_arranger.py parse <input.txt>
```

4. Use the parsed `line_id`, transcript body, and `mask_candidates` to create a broad candidate pool, then cluster by real takeaway and remove weak/repetitive cards before writing the JSON plan. Prefer more usable cards over only the top few highlights, but repeat a topic only when the angle, evidence, or viewer action is materially different.
5. Run render:

```bash
python3 .agents/skills/live-slice-arranger/scripts/slice_arranger.py render <input.txt> <plan.json> > <output.txt>
```

6. Run validate:

```bash
python3 .agents/skills/live-slice-arranger/scripts/slice_arranger.py validate <input.txt> <output.txt>
```

7. Return only the validated batch output unless validation fails.

## Hard Constraints

- Reorder selected timestamp lines only as whole lines.
- Do not split or merge timestamp lines.
- Keep timestamp text exactly copied from source.
- Body text edits are only source-character replacements with ASCII `-`.
- Do not insert, delete, move, normalize, or rewrite body characters.
- If unsure whether to mask a character, preserve it.

## Growth

When behavior changes, update the relevant bundled reference, asset, script, and tests together. Keep the repo-local skill in this folder synchronized with project-level implementation.

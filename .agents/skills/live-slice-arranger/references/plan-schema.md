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
- Create a high-recall candidate pool by default, then cull weak or repetitive cards before writing the final plan.
- Use 5-8 clips for medium transcripts and 8-15 clips for long livestream drafts when the source supports it.
- `title` values do not need to be unique. Repeated themes and repeated headings are allowed only when the selected lines add a materially different angle.
- Keep each `line_id` unique across the plan unless the renderer is changed to support deliberate reuse.

Before finalizing `clips`, run this plan review:

1. Write the one-sentence takeaway of each candidate privately.
2. Group candidates with the same takeaway, same evidence, or same viewer action.
3. Keep the candidate with the strongest hook, most concrete evidence, or clearest decision rule.
4. Keep multiple candidates from the same broad topic only when their takeaways differ.
5. Drop candidates that only repeat a setup, disclaimer, transition, or "this is important" line.

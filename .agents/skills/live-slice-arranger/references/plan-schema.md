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
- Create a high-recall plan by default: include every usable short-video card, not just the strongest few.
- Use 5-8 clips for medium transcripts and 8-15 clips for long livestream drafts when the source supports it.
- `title` values do not need to be unique. Repeated themes and repeated headings are allowed.
- Keep each `line_id` unique across the plan unless the renderer is changed to support deliberate reuse.

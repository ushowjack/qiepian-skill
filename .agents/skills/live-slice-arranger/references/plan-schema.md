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

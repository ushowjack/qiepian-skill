# 切片计划 Schema

模型必须先输出 JSON 计划，再交给脚本渲染。不要手写最终转写行。

```json
{
  "clips": [
    {
      "title": "主题名",
      "takeaway": "这一条短视频让观众记住的唯一结论",
      "selection_reason": "为什么这一条值得做成切片",
      "repeat_group": "可选：重复主题的归类名",
      "repeat_reason": "可选：同主题重复时，这一条新增的角度或强调价值",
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
- `takeaway` 和 `selection_reason` 是必填字段，用来阻止“看到一个主题就切一个”的罗列式输出。
- `title` values do not need to be unique. Repeated themes and repeated headings are allowed only when the selected lines add a materially different angle.
- 如果 `title` 或 `repeat_group` 重复，必须填写 `repeat_reason`。
- Keep each `line_id` unique across the plan unless the renderer is changed to support deliberate reuse.

## 选题流程

先建立较宽候选池，再写最终计划。候选池可以多，最终计划必须精选。

- 中等长度稿件默认保留 5-8 条；长直播稿默认保留 8-15 条。
- 用户明确要求更多时可以放宽数量，但仍然不能覆盖式罗列。
- 每条切片可以是单条强行，也可以是 2-4 行紧凑组合。
- 标题要像短视频主题，不要使用 `主题1`、`片段2`、`重点三` 这类泛化标题。

Before finalizing `clips`, run this plan review privately:

1. Write the one-sentence takeaway of each candidate privately.
2. Group candidates with the same takeaway, same evidence, or same viewer action.
3. Keep the candidate with the strongest hook, most concrete evidence, or clearest decision rule.
4. Keep multiple candidates from the same broad topic only when their takeaways differ.
5. Drop candidates that only repeat a setup, disclaimer, transition, or "this is important" line.
6. Drop a candidate when it only proves that the topic appeared in the transcript, not that it can become a short-video card.

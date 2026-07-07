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
        },
        {
          "line_id": "L000001",
          "role": "support",
          "keep_ranges": [[10, 28]]
        },
        {
          "line_id": "L000001",
          "role": "risk",
          "keep_fragments": ["F002"]
        }
      ]
    }
  ]
}
```

- `line_id` 必须来自 `scripts/slice_arranger.py parse`。
- `mask_ranges` 是要遮罩的正文偏移量，从 0 开始，左闭右开：`[start, end)`。
- `keep_ranges` 是要保留的正文偏移量，渲染器会自动遮罩其余字符。
- `keep_fragments` 是要保留的语义片段 ID，来自 `parse` 输出里的 `semantic_fragments`。
- 同一个 item 只能使用 `mask_ranges`、`keep_ranges`、`keep_fragments` 三者之一。
- 模型不得手写最终转写行。
- `takeaway` 和 `selection_reason` 是必填字段，用来阻止“看到一个主题就切一个”的罗列式输出。
- `title` 不需要唯一。只有当选中行提供了实质不同的角度时，才允许重复主题或重复标题。
- 如果 `title` 或 `repeat_group` 重复，必须填写 `repeat_reason`。
- 同一个 `line_id` 可以在同一条或不同切片里重复使用，但每次必须保留不同语义片段；不能重复使用同一可见片段。

## 语义片段优先

`parse` 会为每一行输出 `semantic_fragments`。这些片段是选稿和重排的基本单位，不要把整行当作唯一单位。

```json
{
  "line_id": "L000001",
  "timestamp": "46:41.025 - 46:43.905",
  "text": "宏观上指标开始变红，这个时候行情真的是要非常非常警惕了。",
  "semantic_fragments": [
    {
      "fragment_id": "F001",
      "start": 0,
      "end": 10,
      "text": "宏观上指标开始变红，",
      "kind": "condition"
    },
    {
      "fragment_id": "F002",
      "start": 10,
      "end": 28,
      "text": "这个时候行情真的是要非常非常警惕了。",
      "kind": "risk"
    }
  ]
}
```

允许把一句话拆成多次使用同一时间戳，例如先放结论，再放条件：

```json
{
  "title": "指标变红要警惕",
  "takeaway": "宏观指标变红时行情要警惕",
  "selection_reason": "同一时间戳内同时有条件和结论，拆开后 hook 更强",
  "items": [
    {"line_id": "L000001", "role": "hook", "keep_fragments": ["F002"]},
    {"line_id": "L000001", "role": "support", "keep_fragments": ["F001"]}
  ]
}
```

如果 `semantic_fragments` 过粗，可以使用 `keep_ranges` 精确保留更小片段；但最终仍然必须通过校验，不能出现只剩半句话的低连贯片段。

## 选题流程

先建立较宽候选池，再写最终计划。候选池可以多，最终计划必须精选。

- 中等长度稿件默认保留 5-8 条；长直播稿默认保留 8-15 条。
- 用户明确要求更多时可以放宽数量，但仍然不能覆盖式罗列。
- 每条切片可以是单条强行，也可以是 2-4 行紧凑组合。
- 标题要像短视频主题，不要使用 `主题1`、`片段2`、`重点三` 这类泛化标题。

最终确定 `clips` 前，私下执行以下计划审查：

1. 私下写出每个候选的一句话 takeaway。
2. 将 takeaway、证据或观众行动相同的候选分组。
3. 保留 hook 最强、证据最具体或决策规则最清楚的候选。
4. 只有 takeaway 不同时，才保留同一大主题下的多个候选。
5. 删除只是在重复铺垫、免责声明、转场或“这很重要”的候选。
6. 如果候选只能证明该主题在转写稿里出现过，而不能成为短视频卡片，也删除。
7. 私下检查拼接后的可见文本是否通顺；如果低连贯，优先替换片段、补相邻上下文、调整顺序，仍不通顺就删除。

Status: ready-for-agent

# 支持同一时间戳行拆成多个语义片段输出

## Parent

.scratch/semantic-fragment-slicing/PRD.md

## What to build

让 `live-slice-arranger` 能在最终输出中重复使用同一源 timestamp。每次重复使用都必须保留不同的正文可见片段，其余字符仍由 ASCII `-` 遮罩。这样同一句话可以拆成“条件”和“结论”等多个语义片段，并按短视频节奏重新排序。

示例目标行为：

```text
46:41.025 - 46:43.905 ---------，这-时候行情真的是要非常非常警惕了。
46:41.025 - 46:43.905 宏观上指标开始变红，-----------------。
```

## Acceptance criteria

- [ ] 渲染器允许同一 `line_id` 或 timestamp 在输出中出现多次。
- [ ] 校验器允许同一 timestamp 重复，但要求重复行的可见正文片段不能完全相同。
- [ ] 校验器仍然拒绝任何插入、删除、改写、标点规范化或 Unicode 横线。
- [ ] 新增最小测试覆盖同一源行拆出两个不同可见片段并通过校验。
- [ ] 旧计划中每个 `line_id` 只使用一次的行为继续可用。

## Blocked by

None - can start immediately


Status: ready-for-agent

# parse 输出每行的语义候选片段

## Parent

.scratch/semantic-fragment-slicing/PRD.md

## What to build

增强 `parse` 输出，让每条时间戳行除 `mask_candidates` 外，还给出可供模型选择的 `semantic_fragments`。这些候选片段用于帮助模型识别一句话里的条件、结论、转折、数据点、风险提示和行动规则。

这个能力不需要替模型最终选题，但要提供足够稳定的片段候选，避免模型只能以整行为基础做切片。

## Acceptance criteria

- [ ] `parse` 为每条记录输出 `semantic_fragments`，包含片段 id、正文 offset、可见文本和片段类型。
- [ ] 候选片段至少支持按中文标点、明显连接词、条件词、转折词和结论触发词切分。
- [ ] 片段 offset 必须能直接用于计划保留范围，不能依赖改写后的文本。
- [ ] 片段生成不会破坏现有 `mask_candidates` 输出。
- [ ] 新增样例覆盖“一条 timestamp 内拆出条件片段和结论片段”。

## Blocked by

- .scratch/semantic-fragment-slicing/issues/02-fragment-first-plan-schema.md


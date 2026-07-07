Status: ready-for-agent

# 把计划 schema 升级为片段优先

## Parent

.scratch/semantic-fragment-slicing/PRD.md

## What to build

扩展 JSON 计划格式，让模型能表达“保留哪些语义片段”，由脚本反推遮罩范围。旧的 `mask_ranges` 继续兼容，但推荐新计划使用片段保留范围，减少模型手算遮罩和误留半截句的概率。

建议的新计划概念是：每个 item 可引用同一个源行，并用 `keep_ranges` 或等价字段声明本次输出要保留的正文范围。脚本把未保留的源字符全部渲染为 ASCII `-`。

## Acceptance criteria

- [ ] 计划 schema 支持片段保留范围，并能从保留范围确定最终遮罩。
- [ ] 旧 `mask_ranges` 计划仍能 render 和 validate。
- [ ] 同一个 `line_id` 可以出现在多个 item 中，只要每个 item 的保留片段不同。
- [ ] 文档说明“片段可重排，但只能按完整输出行重排，不能拆时间戳文本”。
- [ ] 新增测试覆盖 `keep_ranges` 与旧 `mask_ranges` 的兼容路径。

## Blocked by

- .scratch/semantic-fragment-slicing/issues/01-allow-repeated-timestamp-fragments.md


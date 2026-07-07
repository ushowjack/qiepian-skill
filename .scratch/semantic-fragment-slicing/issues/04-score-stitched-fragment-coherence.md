Status: ready-for-agent

# 检查拼接后的语句通畅度

## Parent

.scratch/semantic-fragment-slicing/PRD.md

## What to build

增加一条完整的“拼接后通畅度”校验路径。系统不能只判断单个语义片段是否完整，还要判断同一切片内按计划重排后的可见文本是否读起来顺畅、是否缺少上下文、是否出现半截连接词、是否需要从上下行补足一句话。

当通畅度评分低时，校验或辅助输出应给出可执行修复方向：替换为更完整的片段、补入相邻上下文行、调整同 timestamp 片段顺序，或删除该弱片段。

## Acceptance criteria

- [ ] 每条切片渲染后生成可见文本序列，并计算通畅度评分或等价诊断结果。
- [ ] 诊断范围不是单独一句话；至少能结合当前行、同 timestamp 的其他片段、上一行和下一行判断一句话是否被拆断。
- [ ] 低分诊断能区分常见问题：缺少条件、缺少结论、连接词残留、上下文断裂、片段顺序不自然。
- [ ] 低分时输出明确修复建议：替换片段、补相邻行、调整顺序或删除片段。
- [ ] 校验仍保留硬性源文本规则：时间戳逐字复制，正文只能替换为 ASCII `-`。
- [ ] 新增测试覆盖“单行看似不完整，但与上下行拼接后完整”的通过场景。
- [ ] 新增测试覆盖“拼接后仍不通畅，应提示替换或删除”的失败场景。

## Blocked by

- .scratch/semantic-fragment-slicing/issues/01-allow-repeated-timestamp-fragments.md
- .scratch/semantic-fragment-slicing/issues/02-fragment-first-plan-schema.md
- .scratch/semantic-fragment-slicing/issues/03-parse-semantic-fragment-candidates.md


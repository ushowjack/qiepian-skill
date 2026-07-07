Status: ready-for-agent

# 更新 skill 规则、样本和校验用例

## Parent

.scratch/semantic-fragment-slicing/PRD.md

## What to build

把“语义片段切分”和“拼接通畅度检查”沉淀进 repo-local 和全局 `live-slice-arranger` skill。更新引用文档、输出契约、计划 schema、好/坏样本和最小测试，使后续通过 slash 菜单调用时默认按语义片段工作，并在最终输出前检查整条切片是否读起来通畅。

## Acceptance criteria

- [ ] `style-guide` 明确允许同一 timestamp 多次出现，但每次必须保留不同语义片段。
- [ ] `style-guide` 明确要求检查拼接后可见文本的通畅度，低分时优先替换、补上下文、调序或删除。
- [ ] `output-contract` 明确重复 timestamp 的合法条件、非法重复句情形，以及拼接不通畅时的处理策略。
- [ ] `plan-schema` 说明片段优先字段，并保留旧字段兼容说明。
- [ ] 好样本加入“一句话拆成两条相同 timestamp 输出”的正例。
- [ ] 好样本加入“单行不完整但结合上下行后完整”的正例。
- [ ] 坏样本加入“整行残片化但没有按语义片段拆分”的反例。
- [ ] 坏样本加入“片段单独成立但拼接后不通顺”的反例。
- [ ] repo-local skill 与全局 skill 同步。
- [ ] 两个 skill 都通过 `quick_validate.py`。
- [ ] 用 `assets/sample-transcript.md` 或 `assets/0703.txt` 的最小片段跑 parse、render、validate 通过。

## Blocked by

- .scratch/semantic-fragment-slicing/issues/01-allow-repeated-timestamp-fragments.md
- .scratch/semantic-fragment-slicing/issues/02-fragment-first-plan-schema.md
- .scratch/semantic-fragment-slicing/issues/03-parse-semantic-fragment-candidates.md
- .scratch/semantic-fragment-slicing/issues/04-score-stitched-fragment-coherence.md


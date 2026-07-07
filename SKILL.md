---
name: qiepian-skill
description: 直播稿、访谈稿和口播稿的短视频切片选稿与改稿工作流。当 Codex 需要从带时间戳转写文本中筛选高潜力主题、规划切片、遮罩口水词、按样本校准风格、生成可校验的切片稿，或根据用户反馈迭代改稿时使用；不用于视频切割、转码、导出或媒体处理。
---

# 切片 Skill

## 概览

使用本 skill 将带时间戳的直播稿、访谈稿或口播稿转成可复审的短视频切片稿。它只负责选题、切片编排、口水词遮罩、样本校准和改稿校验；不要执行视频切割、转码、导出或其他媒体处理。

## 基调

先把更好的模型输出视为 skill 设计和验证问题，而不是模型训练问题。优先通过收紧工作流、样例、参考文件、脚本和验证样本来提升可预测性，再考虑微调。

修改本 skill 的行为、输出契约或样例前，先阅读 `references/skill-quality-baseline.md`。

## 工作流

1. 读取 `references/input-template.md`，确认用户给了准确的带时间戳直播稿；如果缺少直播稿，只询问这一项。
2. 读取 `references/style-guide.md`、`references/filler-dictionary.md`、`references/sample-training.md`，以及默认好/坏样本 `assets/good-examples.md`、`assets/bad-examples.md`。如果用户指定本地样本或额外口癖词文件，也要读取并优先使用。
3. 用 `python3 scripts/slice_arranger.py parse <input.txt> --filler-file <custom-fillers.txt>` 解析直播稿。没有用户词库时，使用 `assets/custom-fillers.txt`。
4. 使用解析出的行记录、语义片段和遮罩候选，先建立较宽候选池，再按真实 takeaway 聚类。写入 JSON 计划前移除弱卡片、罗列式卡片、拼接后不通顺的片段、口水词过多卡片和同一句重复卡片；只保留短视频有传播潜力的主题。
5. 写计划前读取 `references/plan-schema.md`。每个切片必须有 `takeaway` 和 `selection_reason`；同主题或同标题重复时必须有 `repeat_reason`。
6. 用 `python3 scripts/slice_arranger.py render <input.txt> <plan.json>` 渲染最终输出。
7. 用 `python3 scripts/slice_arranger.py validate <input.txt> <output.txt> --filler-file <custom-fillers.txt>` 校验最终输出。
8. 校验失败时修改 JSON 计划并重新渲染；不要手写最终遮罩后的转写行。校验通过后，只返回已校验的批量输出。

不要手写最终遮罩后的转写行。必须让脚本从原始输入渲染。

## 默认策略

- 用户给原始视频或音频但没有转写文本时，只要求补充带时间戳的转写稿，不处理媒体文件。
- 选稿优先看真实 takeaway：强结论、冲突、反常识、明确风险、数据点、决策规则或观众正在问的问题。
- 不要把整行当作唯一单位；可以在同一时间戳内拆分不同语义片段并重新排序，但最终正文仍只能来自源字符和 ASCII `-`。
- 改稿只通过 JSON 计划和脚本渲染完成，最终转写正文只能用 ASCII `-` 遮罩源字符。
- 校验不通过时修改计划并重新渲染；不要手写最终输出。

## 参考资料

- 阅读 `references/input-template.md` 了解输入格式。
- 阅读 `references/style-guide.md` 了解选题、节奏和改稿标准。
- 阅读 `references/filler-dictionary.md` 了解口癖词和口水词遮罩规则。
- 阅读 `references/plan-schema.md` 了解 JSON 计划结构。
- 阅读 `references/output-contract.md` 了解最终输出契约。

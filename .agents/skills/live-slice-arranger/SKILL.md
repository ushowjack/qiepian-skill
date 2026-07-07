---
name: live-slice-arranger
description: 当需要将带时间戳的直播、访谈或口播转写文本编排为已校验的短视频主题切片时使用；支持模型选择高潜力主题、好/坏样本校准、自定义口癖词文件、保留源文本的 ASCII 连字符遮罩、确定性渲染/校验脚本，以及迭代改稿。不要用于视频切割、转码、导出或媒体处理。
---

# 直播切片编排器

当用户提供带时间戳的直播稿、访谈稿或口播稿，并希望输出主题切片稿时，使用本 skill。

本 skill 只做切片选稿、切片稿生成、口水词遮罩、样本校准和改稿校验；不处理视频、音频、转码、导出或媒体文件。

## 核心规则

不要手写最终转写行。模型只创建 JSON 计划；脚本必须从原始直播稿渲染最终输出，并校验格式、遮罩、口水词残留和重复句。

## 工作流

1. 检查用户输入。至少需要带时间戳的直播稿；如果缺少直播稿，只询问这一项。需要引导用户补齐信息时，读取 `references/input-template.md`。
2. 读取校准材料：
   - `references/input-template.md` 用于了解用户输入形态。
   - `references/style-guide.md` 判断爆款主题、节奏和重复控制。
   - `references/filler-dictionary.md` 判断口癖词和口水词。
   - `references/sample-training.md` 读取或维护好样本、坏样本和用户指定的本地样本。
   - `assets/good-examples.md` 与 `assets/bad-examples.md` 作为默认校准样本；如果用户给了本地样本路径，也要读取。
3. 保存用户直播稿到文本文件。若用户给了额外口癖词文件，记录路径；否则默认使用 `assets/custom-fillers.txt`。
4. 运行 parse，把额外词库传入脚本：

```bash
python3 <skill_dir>/scripts/slice_arranger.py parse <input.txt> --filler-file <custom-fillers.txt>
```

5. 用解析出的 `line_id`、正文、`semantic_fragments` 和 `mask_candidates` 建立候选池。先多抓候选，再按真实 takeaway 聚类，删除弱卡片、罗列式卡片、拼接后不通顺的片段和同一句重复卡片。只保留短视频有传播潜力的主题：强结论、冲突、反常识、明确风险、数据点、决策规则或观众正在问的问题。
6. 写 JSON 计划前读取 `references/plan-schema.md`。每个切片必须写 `takeaway` 和 `selection_reason`；同一主题或标题重复时必须写 `repeat_reason`。
7. 运行渲染：

```bash
python3 <skill_dir>/scripts/slice_arranger.py render <input.txt> <plan.json> > <output.txt>
```

8. 运行校验。使用同一个额外词库文件，必要时按用户要求调整 `--max-clips`：

```bash
python3 <skill_dir>/scripts/slice_arranger.py validate <input.txt> <output.txt> --filler-file <custom-fillers.txt>
```

9. 校验失败时，修改 JSON 计划并重新渲染；不要手改最终输出。校验通过后，终稿必须保存为 `.txt` 文件，并把该文件作为最终交付；对话里只需说明文件路径和校验结果，不要用聊天正文替代终稿文件。

## 硬性约束

- 不要把整行当作唯一单位；先识别每个时间戳范围内的语义片段，必要时结合上下行形成完整语句。
- 可以用 `keep_fragments` 或 `keep_ranges` 拆分同一时间戳，并可重复使用同一时间戳的不同可见片段。
- 同一时间戳不能重复输出同一可见片段。
- 拼接后的可见文本必须通顺；如果不通顺，回到计划里替换片段、补相邻上下文、调整顺序或删除。
- 时间戳文本必须完全复制源文本。
- 正文编辑只能把源字符替换为 ASCII `-`。
- 不要插入、删除、移动、规范化或改写正文字符。
- 不确定是否遮罩某个字符时，保留它。

## 样本沉淀

当用户说某次输出“好/坏/以后照这个/不要这样/把这个词过滤掉”时，读取 `references/sample-training.md`，把反馈沉淀到最小样本或词库。修改行为时同步更新引用文档、样本、脚本和可调用 skill。

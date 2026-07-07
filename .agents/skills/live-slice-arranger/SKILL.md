---
name: live-slice-arranger
description: Use when arranging timestamped livestream, interview, or oral transcript text into validated short-video theme slices; supports model-selected high-potential topics, good/bad sample calibration, custom filler and catchphrase files, source-preserving ASCII-hyphen masking, deterministic render/validation scripts, and iterative draft revision. Do not use for video cutting, transcoding, exporting, or media processing.
---

# Live Slice Arranger

当用户提供带时间戳的直播稿、访谈稿或口播稿，并希望输出主题切片稿时，使用本 skill。

本 skill 只做切片选稿、切片稿生成、口水词遮罩、样本校准和改稿校验；不处理视频、音频、转码、导出或媒体文件。

## Core Rule

不要手写最终转写行。模型只创建 JSON 计划；脚本必须从原始直播稿渲染最终输出，并校验格式、遮罩、口水词残留和重复句。

## Workflow

1. 检查用户输入。至少需要带时间戳的直播稿；如果缺少直播稿，只询问这一项。需要引导用户补齐信息时，读取 `references/input-template.md`。
2. 读取校准材料：
   - `references/input-template.md` for the user input shape.
   - `references/style-guide.md` 判断爆款主题、节奏和重复控制。
   - `references/filler-dictionary.md` 判断口癖词和口水词。
   - `references/sample-training.md` 读取或维护好样本、坏样本和用户指定的本地样本。
   - `assets/good-examples.md` 与 `assets/bad-examples.md` 作为默认校准样本；如果用户给了本地样本路径，也要读取。
3. 保存用户直播稿到文本文件。若用户给了额外口癖词文件，记录路径；否则默认使用 `assets/custom-fillers.txt`。
4. 运行 parse，把额外词库传入脚本：

```bash
python3 <skill_dir>/scripts/slice_arranger.py parse <input.txt> --filler-file <custom-fillers.txt>
```

5. 用解析出的 `line_id`、正文和 `mask_candidates` 建立候选池。先多抓候选，再按真实 takeaway 聚类，删除弱卡片、罗列式卡片和同一句重复卡片。只保留短视频有传播潜力的主题：强结论、冲突、反常识、明确风险、数据点、决策规则或观众正在问的问题。
6. 写 JSON 计划前读取 `references/plan-schema.md`。每个切片必须写 `takeaway` 和 `selection_reason`；同一主题或标题重复时必须写 `repeat_reason`。
7. 运行 render：

```bash
python3 <skill_dir>/scripts/slice_arranger.py render <input.txt> <plan.json> > <output.txt>
```

8. 运行 validate。使用同一个额外词库文件，必要时按用户要求调整 `--max-clips`：

```bash
python3 <skill_dir>/scripts/slice_arranger.py validate <input.txt> <output.txt> --filler-file <custom-fillers.txt>
```

9. 校验失败时，修改 JSON 计划并重新渲染；不要手改最终输出。校验通过后，只返回已校验的批量输出。

## Hard Constraints

- Reorder selected timestamp lines only as whole lines.
- Do not split or merge timestamp lines.
- Keep timestamp text exactly copied from source.
- Body text edits are only source-character replacements with ASCII `-`.
- Do not insert, delete, move, normalize, or rewrite body characters.
- If unsure whether to mask a character, preserve it.

## Sample Growth

当用户说某次输出“好/坏/以后照这个/不要这样/把这个词过滤掉”时，读取 `references/sample-training.md`，把反馈沉淀到最小样本或词库。修改行为时同步更新引用文档、样本、脚本和可调用 skill。

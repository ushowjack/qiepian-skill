---
name: qiepian-skill
description: 本地视频切片工作流，用于规划、生成和校验切片清单与 ffmpeg 命令。当 Codex 需要把长视频或音频拆成片段、创建短视频切片、校验切片时间范围、生成可重复的视频切割命令，或打包切片元数据与字幕 sidecar 时使用。
---

# 切片 Skill

## 概览

使用本 skill 将视频切片需求转成可重复的本地工作流。优先使用现有媒体工具，尤其是 `ffmpeg` 和 `ffprobe`；生成命令前，先把切片决策明确写入清单。

## 基调

先把更好的模型输出视为 skill 设计和验证问题，而不是模型训练问题。优先通过收紧工作流、样例、参考文件、脚本和验证样本来提升可预测性，再考虑微调。

修改本 skill 的行为、输出契约或样例前，先阅读 `references/skill-quality-baseline.md`。

## 工作流

1. 检查任务输入：源媒体路径、期望切片数量或主题、目标时长、输出目录、期望格式，以及是否需要字幕或元数据。
2. 如果缺少关键信息，只询问阻塞执行的那个决策；否则给出保守默认值并说明。
3. 当媒体时长、流信息、帧率或编码细节会影响切割策略时，使用 `ffprobe` 检查源文件。
4. 生成命令前，先创建或更新切片清单。定义清单结构时阅读 `references/clip-manifest.md`。
5. 当需求已有明确切片范围时，用 `scripts/build_ffmpeg_commands.py` 生成命令。命令需要编码、字幕或精度调整时阅读 `references/ffmpeg-patterns.md`。
6. 尽可能通过文件存在性、时长、流布局和小样本抽查来验证输出。
7. 将生成资产放在清晰的输出目录中，避免覆盖源媒体。

## 直播稿切片编排

当用户提供带时间戳的直播、访谈或口播转写文本，并希望生成短视频切片稿时，使用此模式。

1. 读取 `references/input-template.md`，确认用户给了准确的带时间戳直播稿；如果缺少直播稿，只询问这一项。
2. 读取 `references/style-guide.md`、`references/filler-dictionary.md`、`references/sample-training.md`，以及默认好/坏样本 `assets/good-examples.md`、`assets/bad-examples.md`。如果用户指定本地样本或额外口癖词文件，也要读取并优先使用。
3. 用 `python3 scripts/slice_arranger.py parse <input.txt> --filler-file <custom-fillers.txt>` 解析直播稿。没有用户词库时，使用 `assets/custom-fillers.txt`。
4. 使用解析出的行记录和遮罩候选，先建立较宽候选池，再按真实 takeaway 聚类。写入 JSON 计划前移除弱卡片、罗列式卡片、口水词过多卡片和同一句重复卡片；只保留短视频有传播潜力的主题。
5. 写计划前读取 `references/plan-schema.md`。每个切片必须有 `takeaway` 和 `selection_reason`；同主题或同标题重复时必须有 `repeat_reason`。
6. 用 `python3 scripts/slice_arranger.py render <input.txt> <plan.json>` 渲染最终输出。
7. 用 `python3 scripts/slice_arranger.py validate <input.txt> <output.txt> --filler-file <custom-fillers.txt>` 校验最终输出。
8. 校验失败时修改 JSON 计划并重新渲染；不要手写最终遮罩后的转写行。校验通过后，只返回已校验的批量输出。

不要手写最终遮罩后的转写行。必须让脚本从原始输入渲染。

## 命令生成

对于由清单驱动的任务，使用命令生成器：

```bash
python3 scripts/build_ffmpeg_commands.py clips.json
python3 scripts/build_ffmpeg_commands.py clips.json --write-shell exports/cut.sh
```

脚本会打印 shell 安全的 `ffmpeg` 命令，并校验切片 id、时间范围、源路径和输出名称。默认不会执行命令。

## 默认策略

- 当可以接受近似关键帧对齐边界时，使用 stream copy 做快速、无损切割。
- 当需要精确到帧的切割、硬字幕、滤镜或跨编码兼容性时，重新编码。
- 当用户需要审阅、上传或下游编辑时，把源文件派生的元数据 sidecar 放在导出切片旁边。
- 自动化优先使用 JSON 清单；只有交给电子表格时才使用 CSV。

## 参考资料

- 阅读 `references/clip-manifest.md` 了解清单 schema 和命名规则。
- 阅读 `references/ffmpeg-patterns.md` 了解命令模式和切割质量取舍。

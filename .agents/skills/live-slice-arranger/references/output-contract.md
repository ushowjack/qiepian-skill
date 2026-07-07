# 切片输出契约

最终输出只能包含主题标题和被选中的时间戳行。

```text
#主题名
00:14.580 - 00:26.900 -我觉得这个地方--特别关键
```

Hard rules:

- Timestamp text must be copied exactly.
- Body length must equal the source body length.
- Body edits are limited to replacing source characters with ASCII `-`.
- No insertion, deletion, movement, punctuation normalization, or width conversion.
- Unicode dash characters such as `–`, `—`, `−`, and `－` are forbidden.
- If uncertain, preserve the source character.

## 质量规则

- 输出是主题切片稿，不是完整摘要；不要为了覆盖所有话题而保留弱切片。
- 不允许 `#主题1`、`#片段2`、`#重点三` 这类泛化标题。
- 同一句或只去掉口水词后等价的一句话不能重复出现。
- 同一大主题可以重复，但必须服务于短视频强调：新增角度、证据、风险、观众动作或结论。
- 硬口水词、重复口癖词和用户指定口癖词应尽量被 ASCII `-` 遮罩。

## 校验命令

```bash
python3 <skill_dir>/scripts/slice_arranger.py validate <input.txt> <output.txt> --filler-file <custom-fillers.txt>
```

如用户明确要更多切片，可以提高 `--max-clips`；如用户明确要覆盖更多原文，可以提高 `--max-line-coverage`。不要为了通过校验而手改最终输出，必须回到 JSON 计划重新渲染。

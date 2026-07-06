# Slice Output Contract

Final output must contain only topic headings and selected timestamp lines.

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

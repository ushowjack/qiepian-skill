# 切片清单参考

运行破坏性或耗时的媒体命令前，先用清单让切片决策可审阅。

## JSON 结构

```json
{
  "source": "input/source.mp4",
  "output_dir": "exports/clips",
  "defaults": {
    "extension": "mp4",
    "mode": "stream-copy"
  },
  "clips": [
    {
      "id": "clip-001",
      "start": "00:00:12.500",
      "end": "00:00:42.000",
      "title": "开场钩子"
    }
  ]
}
```

## 必填字段

- `source`：源媒体文件路径。
- `output_dir`：生成切片的写入目录。
- `clips[].id`：稳定的小写 id。可使用字母、数字、`_`、`.` 或 `-`。
- `clips[].start`：包含该位置的开始时间。
- `clips[].end` 或 `clips[].duration`：不包含该位置的结束时间，或切片持续时长。

## 时间格式

接受以下格式：

- `SS`
- `SS.mmm`
- `MM:SS`
- `MM:SS.mmm`
- `HH:MM:SS`
- `HH:MM:SS.mmm`

审阅或共享清单时，将生成输出规范化为 `HH:MM:SS.mmm`。

## 命名规则

- 在多次修订之间保持切片 id 稳定，方便比较导出结果。
- 将人类可读文本放在 `title` 中；不要依赖标题生成文件名。
- 有顺序的切片使用补零数字后缀，例如 `clip-001`。
- 将生成文件存入 `output_dir`；除非用户明确要求，不要把切片放在源媒体旁边。

## 可选 Sidecar

当下游工具需要上下文时，添加 sidecar：

- `metadata_json`：每个切片的结构化元数据。
- `subtitle_srt`：每个切片的字幕文件。
- `notes_md`：审阅备注或编辑理由。

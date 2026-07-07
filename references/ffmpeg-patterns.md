# FFmpeg 模式参考

优先使用 `ffmpeg` 和 `ffprobe`，不要自写媒体解析或转码逻辑。

## 检查源媒体

```bash
ffprobe -hide_banner -show_format -show_streams -print_format json input.mp4
```

选择切割策略前，检查时长、流数量、编码、帧率、音频布局和字幕。

## 快速 Stream Copy

```bash
ffmpeg -hide_banner -y -ss 00:00:12.500 -to 00:00:42.000 -i input.mp4 -map 0 -c copy exports/clips/clip-001.mp4
```

适用于快速本地草稿，或可以接受关键帧对齐边界的场景。它不会造成质量损失，但可能无法精确到帧。

## 精确重新编码

```bash
ffmpeg -hide_banner -y -i input.mp4 -ss 00:00:12.500 -to 00:00:42.000 -map 0 -c:v libx264 -preset medium -crf 18 -c:a aac -b:a 192k exports/clips/clip-001.mp4
```

当精确时间点、滤镜处理或上传兼容性比速度更重要时使用此方式。

## 字幕提取

```bash
ffmpeg -hide_banner -y -i input.mp4 -map 0:s:0 exports/clips/clip-001.srt
```

提取字幕前，先用 `ffprobe` 确认流索引。

## 验证

```bash
ffprobe -hide_banner -show_entries format=duration -of default=nw=1:nk=1 exports/clips/clip-001.mp4
```

比较实际时长与清单时长；当切点有编辑意义时，抽查样本帧或播放效果。

<!-- @format -->

# AGENTS.md

## Instructions

- 使用中文输出文档
- 每次处理好文档后都询问用户是否要提交 git。
- 用户已更新偏好：每次修改完文件后自动提交 git，不再反复询问。
- 每次修改实现、脚本、引用文档或样例后，都同步更新可调用 skill。
- 项目下必须保留可调用 repo-local skill：`.agents/skills/live-slice-arranger/`。
- 为了让 slash 菜单出现 `/live-slice-arranger`，还要同步全局 skill：`/Users/ushowjack/.codex/skills/live-slice-arranger/`。
- 修改 skill 后运行 `python3 /Users/ushowjack/.codex/skills/.system/skill-creator/scripts/quick_validate.py .agents/skills/live-slice-arranger` 和同一路径的全局 skill 校验。
- 使用 SSH 提交 GitHub。
- 不要重复造轮子，尽可能使用已经存在的依赖库实现。

## Project Notes

- This repository is a Codex skill package. Keep `SKILL.md` concise and put detailed reference material under `references/`.
- Prefer battle-tested media tools such as `ffmpeg` and `ffprobe` for video and audio operations.
- Add scripts only when they remove repeated, error-prone command construction or validation work.

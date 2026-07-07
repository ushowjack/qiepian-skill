<!-- @format -->

# AGENTS.md

**必须使用中文输出文档**

## 指令

- 使用中文输出文档
- 每次处理好文档后都询问用户是否要提交 git。
- 用户已更新偏好：每次修改完文件后自动提交 git，不再反复询问。
- 每次修改实现、脚本、引用文档或样例后，都同步更新可调用 skill。
- 项目下必须保留可调用 repo-local skill：`.agents/skills/live-slice-arranger/`。
- 为了让 slash 菜单出现 `/live-slice-arranger`，还要同步全局 skill：`/Users/ushowjack/.codex/skills/live-slice-arranger/`。
- 修改 skill 后运行 `python3 /Users/ushowjack/.codex/skills/.system/skill-creator/scripts/quick_validate.py .agents/skills/live-slice-arranger` 和同一路径的全局 skill 校验。
- 使用 SSH 提交 GitHub。
- 不要重复造轮子，尽可能使用已经存在的依赖库实现。
- 本 skill 只做切片选稿、切片稿生成、口水词遮罩、样本校准和改稿校验；不做视频切割、转码、导出或其他媒体处理。

## 项目说明

- 本仓库是 Codex skill 包。保持 `SKILL.md` 简洁，把详细参考资料放在 `references/` 下。
- 只有当脚本能消除重复且易出错的转写解析、渲染或校验工作时，才新增脚本。

## Agent skills

### Issue tracker

Issues are tracked as local markdown files under `.scratch/<feature-slug>/`; external PRs are not a triage surface. See `docs/agents/issue-tracker.md`.

### Triage labels

Use the default five-state triage vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

This repo uses a single-context domain-doc layout: root `CONTEXT.md` plus `docs/adr/`. See `docs/agents/domain.md`.

# 主题切片风格指南

默认目标是“爆款主题切片”，不是按直播顺序罗列所有话题。每条切片都要让观众愿意停留、转发或记住一个判断。

## 短视频节奏

1. 用强结论、冲突、反常识或观众正在问的问题开头。
2. 把互动、背景、铺垫放在 hook 后面。
3. 例子只在能强化观点时保留。
4. 结尾最好落到明确观点、判断规则、风险边界或可记住的一句话。

## 精选而不是罗列

- 先建立高召回候选池，再删掉弱卡片；最终输出必须精选。
- For a medium transcript, aim for 5-8 clips when enough source lines exist.
- For a long livestream draft, aim for 8-15 clips when enough source lines exist.
- A clip may be a single strong timestamp line or a compact group of 2-4 lines.
- 不要因为一个主题在原文出现过就切；它必须有短视频传播理由。
- Topic headings may repeat only when the source returns to the same theme from a clearly different angle.
- Do not force topic diversity if repeated themes produce stronger short-video cards, but each repeated theme must add a new claim, risk, data point, audience question, or action rule.

## Topic Quality Gate

Keep a candidate only when it has at least one of these signals:

- A concrete conclusion, warning, decision rule, or counterintuitive claim.
- A specific data point, named event, timing window, or causal chain.
- A viewer-facing answer to a question the audience is likely already asking.
- A clear risk distinction between two similar choices, sectors, companies, or time horizons.
- A sentence that can become a hook without rewriting the source text.

Drop or merge a candidate when it is mostly:

- Compliance setup, throat-clearing, live-room interaction, or generic context.
- A restatement of a nearby card's conclusion with weaker evidence.
- A transition that only says the next point is important.
- A long explanation where no single line can serve as a hook, answer, or decision rule.
- A topic label with no strong line underneath.

## Dryness Gate

输出要更干净，但不能改写原文：

- 优先遮罩 `mask_candidates` 里的硬口水词、重复口癖词和用户指定口癖词。
- 软口水词只在遮掉后不破坏语义和节奏时处理。
- 不为了“干净”删除整行；如果一行删到只剩空泛语气，就整条候选降权或删除。
- 保留必要重复：短视频为了强调同一个判断，可以让主题重复出现；但不能让同一句话或同一个空泛语气反复出现。

## Repetition Control

Cluster candidates by their real answer, not by the heading text. If two clips would make the viewer take the same note, keep the stronger one.

Repeated themes are allowed only when the angle differs, for example:

- Same AI selloff theme, but one card explains the news trigger and another explains the capital-expenditure indicator.
- Same consumption theme, but one card covers social retail data and another covers property-sales transmission.
- Same risk theme, but one card gives near-term earnings-season risk and another gives long-term depreciation pressure.

Avoid wheel-spinning output:

- Do not split one point into multiple cards just because the transcript repeats it.
- Do not keep adjacent lines that say "this is important" without adding the actual reason.
- Do not use multiple headings that differ only in wording while the selected lines make the same conclusion.
- Prefer one compact 2-4 line card over two thin cards when the second card only repeats the first card's setup.

Do not invent transitions. Reorder whole timestamp lines only.

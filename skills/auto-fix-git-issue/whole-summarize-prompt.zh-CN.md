---
title: 整体交付检查点总结提示词
---

<div align="center">

[English](whole-summarize-prompt.md) | **中文**

</div>

# 整体交付检查点总结提示词

在检查点 3（`whole_checkpoint`）使用：SDD 已完成（其收尾调用 `superpowers:finishing-a-development-branch` 并创建 PR）。

## 输入

- Issue、已批准的 Spec、plan
- 交付分支的 `git log` / `git diff --stat`
- SDD 收尾总结（含 Rulings；SDD 账本保留在 `<worktree>/.superpowers/sdd/<plan>/`）
- 最终 whole-branch review 结果，以及跑过 fix wave 时的 scoped re-review 结果
- 收尾创建的 PR

如果 final review 结果不可用（self-review fallback，或压缩后丢失），在 Final review 小节说明；不要从摘要重建。

## 产出

按下面格式生成 markdown 总结文档，保存路径为：`<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_3.md`。`<supervisor-session-id>` 由 supervisor 从当前会话取，若上下文没有它，且宿主不暴露 session id，使用 `supervisor-<YYYYMMDD-HHMMSS>`。

可选的 `<details>` 附录在最终 summary 里是 raw HTML；不要包在代码围栏里。保留内部 Markdown 前后的空行，GitHub 才会把它渲染成折叠区块。

粘贴这两份报告时，把报告内部的标题降级，使其位于 `###` 小节标题之下；除此之外，抹除敏感信息后逐字保留原文。

**总结文档是给 Issue 提出者查看的，因此它的语言必须与 Issue 原文一致**；例如，Issue 是中文，总结文档也必须是中文。

```markdown
### Delivered

<!--
What changed, grouped by area.
-->

### Tests

<!--
Commands run and a pass/fail summary. Omit if none.
-->

### Final review

<!--
The reviewer's verdict (Ready to merge? Yes / No / With fixes) and the scoped re-review outcome. Add one row per finding at Critical/Important/Minor with its file:line and disposition: fixed in the fix wave, deferred, or residual with ruling. Group Minor items into Deferred minors when they are not individually actionable. If the review found no findings, write "No findings; ready to merge." instead of the table. If the review result was unavailable, say so.
-->

| Severity | Finding (file:line) | Resolution | Re-review |
|---|---|---|---|
| <Severity> | <one-line finding, `path:line`> | <fixed in fix wave / deferred / residual with ruling> | <ADDRESSED / NOT ADDRESSED / clean / no fix wave> |

> Automated final review history; the PR diff is the source of truth. Residual findings need human judgment.

<!--
Optional: include the original reports in a collapsed appendix for reviewers who want them, or delete this block. Redact local absolute paths, session/delegation identifiers, and secrets. The appendix is outside the visible summary's word target.
-->

<details>
<summary>Final review details</summary>

### Reviewer report

<!-- Paste the reviewer report here, verbatim after redaction. -->

### Scoped re-review

<!-- Paste the scoped re-review report here, verbatim after redaction; omit this section if no fix wave ran. -->

</details>

### Deferred minors

<!--
Known follow-ups, if any. Omit if none.
-->

### Decisions

<!--
Key decisions made during execution (including the finishing branch/PR choice and base branch), with a pointer to the details. Omit if none.
-->

### PR

<!--
The link.
-->

### Next

Human review.

<!--Target 150–300 words for the visible summary. Hard cap 1,000 words. The optional <details> appendix is outside this target; keep it limited to the two reports. Write for readers with no background in the repo.-->

<!-- Writing guide: fill in each section's comment; remove all HTML comments (including this line) when writing the final summary. -->
```

## 不要

- 不要粘贴完整测试日志、diff、SDD 账本或转录。
- 不要在摘要或附录里包含本地绝对路径（worktree / 账本等）或内部流程信息。
- 不要包含密钥或凭据。
- 不要在可见摘要里粘贴完整 reviewer 报告；它只能出现在可选的折叠 `<details>` 附录里，且必须先抹除本地绝对路径、session/delegation 标识和密钥。
- 总结由 supervisor 通过 `scripts/upload_messages` 统一上传，不要用其他方式自行上传。

## 上传

由 supervisor 执行下面的命令；PR URL 在 Gitea 上时加 `--type gitea`，默认是 GitHub。

```bash
scripts/upload_messages --event whole_done --pr <pr-url> <repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_3.md
```

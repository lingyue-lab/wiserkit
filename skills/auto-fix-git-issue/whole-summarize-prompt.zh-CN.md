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
- SDD 收尾总结（含 Rulings；SDD 账本在收尾时删除）
- 最终审查结果
- 收尾创建的 PR

## 产出

按下面格式生成 markdown 总结文档，保存路径为：`<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_3.md`。`<supervisor-session-id>` 由 supervisor 从当前会话取，若上下文没有它，且宿主不暴露 session id，使用 `supervisor-<YYYYMMDD-HHMMSS>`。

```markdown
### Delivered

<!--
What changed, grouped by area.
-->

### Tests & review

<!--
Commands run and a pass/fail summary; the review verdict.
-->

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

<!--Target 150–300 words. Hard cap 1,000 words. Write for readers with no background in this pipeline.-->

<!-- Writing guide: fill in each section's comment; remove all HTML comments (including this line) when writing the final summary. -->
```

## 不要

- 不要粘贴完整测试日志、diff、SDD 账本或转录。
- 不要包含本地绝对路径（worktree / 账本等）或内部流程信息。
- 不要包含密钥或凭据。
- 总结由 supervisor 通过 `scripts/upload_messages` 统一上传，不要用其他方式自行上传。

## 上传

由 supervisor 执行：

```bash
scripts/upload_messages --event whole_done --pr <pr-url> <repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_3.md
```

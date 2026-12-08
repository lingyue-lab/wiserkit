---
title: plan 检查点总结提示词
---

<div align="center">

[English](plan-summarize-prompt.md) | **中文**

</div>

# plan 检查点总结提示词

在检查点 2（`plan_checkpoint`）使用：plan 已写好、执行开始之前。

## 输入

- Issue 与已批准的 Spec
- plan

## 产出

按下面格式生成 markdown 总结文档，保存路径为：`<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_2.md`。`<supervisor-session-id>` 由 supervisor 从当前会话取，若上下文没有它，且宿主不暴露 session id，使用 `supervisor-<YYYYMMDD-HHMMSS>`。

**总结文档是给 Issue 提出者查看的，因此它的语言必须与 Issue 原文一致**；例如，Issue 是中文，总结文档也必须是中文。

```markdown
### Spec

<!--
A one-line recap; do not restate the full Spec.
-->

### Plan

<!--
Task/phase count, key deliverables, and the execution method.
-->

### Root cause

<!--
Root cause analysis. Only for bug report issues: include the bug trigger conditions, the trigger path, and the fix approach. Plain language, for readers with no background in the repo. Omit if the issue is not a bug report.
-->

### Risks

<!--
Plan-level trade-offs or open decisions; state how they were resolved. Omit if none.
-->

### Decisions

<!--
Key decisions and their basis (Issue/codebase/Spec/plan). Omit if none.
-->

### Next

Execution.

<!--Target 150–300 words. Hard cap 1,000 words. Write for readers with no background in the repo.-->

<!-- Writing guide: fill in each section's comment; remove all HTML comments (including this line) when writing the final summary. -->
```

## 不要

- 不要粘贴 plan 或 Spec 全文、task brief 或转录。
- 不要包含本地绝对路径（spec / plan / handoff 等）或内部流程信息。
- 不要包含密钥或凭据。
- 总结由 supervisor 通过 `scripts/upload_messages` 统一上传，不要用其他方式自行上传。

## 上传

由 supervisor 执行下面的命令；Issue URL 在 Gitea 上时加 `--type gitea`，默认是 GitHub。

```bash
scripts/upload_messages --event plan_done --issue <issue-url> <repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_2.md
```

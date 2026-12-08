---
title: 头脑风暴检查点总结提示词
---

<div align="center">

[English](brainstorming-summarize-prompt.md) | **中文**

</div>

# 头脑风暴检查点总结提示词

在检查点 1（`brainstorming_checkpoint`）使用：`superpowers:brainstorming` 子代理产出了已批准的 Spec 之后、派发 `superpowers:writing-plans` 之前。

## 输入

- Issue（标题、正文、评论）
- 已批准的 Spec（文件路径）
- builder-check 的发现与 supervisor 的分诊结果
- supervisor 到目前为止的 Ruling

## 产出

按下面格式生成 markdown 总结文档，保存路径为：`<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_1.md`。`<supervisor-session-id>` 由 supervisor 从当前会话取，若上下文没有它，且宿主不暴露 session id，使用 `supervisor-<YYYYMMDD-HHMMSS>`。

**总结文档是给 Issue 提出者查看的，因此它的语言必须与 Issue 原文一致**；例如，Issue 是中文，总结文档也必须是中文。

```markdown
### Issue

<!--
Number and a one-line problem statement.
-->

### Spec

<!--
The approved design in 3–6 bullets: behavior, interfaces, constraints.
-->

### Review

<!--
Material findings from the design review and how they were resolved (or "nothing important left").
-->

### Decisions

<!--
Key decisions and their basis (Issue/codebase). Omit if none.
-->

### Out of scope

<!--
What the Spec explicitly excludes.
-->

### Next

The plan dispatch.

<!--Target 150–300 words. Hard cap 1,000 words. Write for readers with no background in the repo.-->

<!-- Writing guide: fill in each section's comment; remove all HTML comments (including this line) when writing the final summary. -->
```

## 不要

- 不要粘贴 Spec 全文、Issue 全文、转录或 diff。
- 不要包含本地绝对路径（spec / plan / handoff 等）或内部流程信息。
- 不要包含密钥或凭据。
- 总结由 supervisor 通过 `scripts/upload_messages` 统一上传，不要用其他方式自行上传。

## 上传

由 supervisor 执行下面的命令；Issue URL 在 Gitea 上时加 `--type gitea`，默认是 GitHub。

```bash
scripts/upload_messages --event brainstorming_done --issue <issue-url> <repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/checkpoint_1.md
```

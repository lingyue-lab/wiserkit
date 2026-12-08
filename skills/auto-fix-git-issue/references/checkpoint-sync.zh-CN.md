---
title: 检查点同步
---

<div align="center">

[English](checkpoint-sync.md) | **中文**

</div>

# 检查点同步

属于 `auto-fix-git-issue` 技能。

定义三个检查点总结、Ruling 上传入口和最终审查摘要。checkpoint 3 的 Delivery Summary 包含 SDD final whole-branch review。

## 检查点

三个检查点：brainstorming 之后（checkpoint 1）、plan 之后（checkpoint 2）、执行并创建 PR 之后（checkpoint 3）。每个检查点按对应提示词生成总结，并用提示词「上传」节的命令调用 `scripts/upload_messages`，发布为 Issue/PR 评论。

| # | 检查点 | 时机 | 提示词模板 |
|---|--------|------|-----------|
| 1 | brainstorming_checkpoint | Spec 批准之后 | [brainstorming-summarize-prompt.zh-CN.md](../brainstorming-summarize-prompt.zh-CN.md) |
| 2 | plan_checkpoint | plan 批准之后 | [plan-summarize-prompt.zh-CN.md](../plan-summarize-prompt.zh-CN.md) |
| 3 | whole_checkpoint | finishing 创建 PR 之后 | [whole-summarize-prompt.zh-CN.md](../whole-summarize-prompt.zh-CN.md) |

命令与提示词路径相对本技能目录；执行前先 `cd` 到该目录，或使用绝对路径。checkpoint 3 只发一条 Delivery Summary（`whole_done`）；final review 摘要包含在内。

## Rulings

每次批准、拒绝和转发的人类回答都通过同一个入口上传，格式为 `Ruling: <what you decided> — <why>`：

```bash
scripts/upload_messages --event triage --issue <issue-url> "Ruling: ... — ..."
```

Gitea Issue 在命令中加 `--type gitea`；默认是 GitHub（`--type github`）。

## 失败处理

`scripts/upload_messages` 通过 `gh`（默认）发布到 GitHub Issue/PR，通过 `gt`（`--type gitea`）发布到 Gitea Issue/PR；其他 Issue 系统按“未同步”处理。若没有 Issue URL、所选 CLI（`gh` 或 `gt`）不可用，或某次上传失败，该次上传按“未同步”处理并继续；若 finishing 因此无法创建 PR（测试失败、仓库规则要求先由人类 review 等），停在 checkpoint 3 之前，向人类报告并等待决定，checkpoint 3 的 Delivery Summary 不上传。

失败时只报告脚本错误；不要打印待发内容、重试或拆分长文本。

## 最终审查

checkpoint 3 的 Delivery Summary 包含 SDD final whole-branch review。可见部分是结构化摘要：

- reviewer 的 verdict（Ready to merge? Yes / No / With fixes）和 scoped re-review 结论；
- findings 表：`Severity | Finding (file:line) | Resolution | Re-review`，Resolution 为 fixed in the fix wave / deferred / residual with ruling，Re-review 为 ADDRESSED / NOT ADDRESSED / clean / no fix wave；
- 声明："Automated final review history; the PR diff is the source of truth. Residual findings need human judgment."

可见摘要保持在 150–300 词目标内；Minor 项可以归入 Deferred minors。如果 review 没有 findings，写明 "No findings; ready to merge."，不用表格。

可选的折叠 `<details>` 附录可以逐字放 reviewer 报告和 scoped re-review 报告，但要先抹除本地绝对路径、session/delegation 标识和密钥。附录不计入可见摘要的字数目标。在 Delivery Summary 里它是 raw HTML；不要包在代码围栏里，并保留内部 Markdown 前后的空行。

final review 发生在 SDD 内部、finishing 创建 PR 之前。如果 checkpoint 3 时结果不可用（self-review fallback，或压缩后丢失），在 Delivery Summary 里说明；不要从摘要重建。

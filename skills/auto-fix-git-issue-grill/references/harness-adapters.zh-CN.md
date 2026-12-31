---
title: 宿主适配器映射
---

<div align="center">

[English](harness-adapters.md) | **中文**

</div>

# 宿主适配器映射

属于 `auto-fix-git-issue-grill` 技能。

将本技能中的宿主无关操作映射到受支持宿主的具体工具。

## 必需的 `mattpocock/skills` 技能

- `grilling`（允许模型调用）
- `domain-modeling`（允许模型调用）
- `to-spec`（`disable-model-invocation: true` — 在本流水线内显式加载）
- `to-tickets`（`disable-model-invocation: true` — 在本流水线内显式加载）
- `implement-spec`（`disable-model-invocation: true` — 在本流水线内显式加载）
- `tdd`（允许模型调用）
- `code-review`（允许模型调用）
- `pr`（允许模型调用）

`grill-with-docs` 本身只是调用 `grilling` 和 `domain-modeling` 的薄包装（且标记了 `disable-model-invocation: true`）。直接调用 `grilling` 和 `domain-modeling` 可避开模型调用限制并保持完全一致的行为。

## 适配表

| 关注点 | Hermes Agent | Google Antigravity |
|---|---|---|
| 检查 `mattpocock-skills` 是否可用 | 在已安装插件/技能中检查上述 8 个必需技能（`hermes plugins list` 或技能索引） | 在当前会话技能列表或已安装插件中检查 `mattpocock-skills` 及上述 8 个必需技能 |
| 缺失时安装 `mattpocock-skills` | 引导用户安装 `https://github.com/mattpocock/skills` 到 Hermes 技能/插件目录 | 引导用户在 Antigravity Customizations / Marketplace 中安装或启用 `mattpocock-skills`；不要运行 `hermes` CLI 命令 |
| 加载技能（含 `disable-model-invocation: true`） | `skill_view("<skill-name>")`（若被索引隐藏，则读取其已安装的 `SKILL.md` 路径） | 直接读取该技能已安装的 `SKILL.md` 路径（不复制、不改写、不内置其文件） |
| `implement-spec` 子代理委派 | `delegate_task`（`goal`、`context`）；显式传入 `<worktree>`，通过 `git worktree add` 管理 ticket worktree 时保持 `delegation.worktree_isolation: false` | `invoke_subagent`（`TypeName: "self"`、`Role`、`Prompt`、`Workspace: "inherit"`），在 `Prompt` 中显式传入 `<worktree>` 与 ticket 路径 |
| 终端 cwd 行为 | 跨调用保留；传 `workdir=` 或显式 `cd <worktree>` | 每次 `run_command` 都是新 shell 会话；命令前总是加 `cd <worktree> && ...` 或传 `-C <worktree>` |
| 阻塞规则 | 仅 `delegate_task` 子代理可执行重复轮询或 `sleep N` | 仅 `invoke_subagent` 子代理可执行重复轮询或 `sleep N`；等待被动唤醒而非轮询 |
| 向人类升级提问 | `clarify` | `ask_question` |

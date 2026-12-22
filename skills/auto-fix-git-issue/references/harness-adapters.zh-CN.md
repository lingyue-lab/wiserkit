---
title: 宿主适配器映射
---

<div align="center">

[English](harness-adapters.md) | **中文**

</div>

# 宿主适配器映射

属于 `auto-fix-git-issue` 技能。

将本技能中与宿主无关的流水线概念映射到每个受支持宿主的实际工具、命令和运行时行为。

## 映射表

| 关注点 | Hermes Agent | Google Antigravity |
|---|---|---|
| 检查 `superpowers` 是否可用 | 运行 `hermes plugins show superpowers` | 检查当前会话技能列表是否包含 `brainstorming`、`writing-plans`、`subagent-driven-development`、`finishing-a-development-branch` 和 `using-git-worktrees`（或在 Customizations / Marketplace 中查看已安装插件） |
| 缺失时安装 `superpowers` | 运行 `hermes plugins install obra/superpowers --enable` | 引导用户在 Antigravity 的 Customizations / Marketplace 中安装或启用 `superpowers`；不要运行 `hermes` CLI 命令 |
| 按名加载技能 | `skill_view("superpowers:<name>")` | 读取会话技能列表中显示的 `SKILL.md` 路径；不得复制、改写或 vendoring `superpowers` 文件 |
| 子代理委派工具 | `delegate_task`（`role`、`goal`、`context`） | `invoke_subagent`（`TypeName: "self"`、`Role`、`Prompt`、`Workspace: "inherit"`，并在 `Prompt` 中写明 worktree 绝对路径） |
| 交互门期间禁止子代理调用的工具 | `clarify`、`send_message` | `ask_question`、`send_message` |
| 交互门后的 Resume | 旧 child 保持停止；携带 `gate_answered` 派发新 child | 保持相同协议：旧 child 保持停止；携带 `gate_answered` 调用新子代理 |
| `live_transcript` 字段 | 宿主返回的脱敏操作日志路径 | 传 `null`（`invoke_subagent` 不暴露 `live_transcript` 路径，完成后会自动唤醒父会话） |
| 会话历史 / 数据库说明 | Hermes profile 的 `state.db` | 宿主会话 transcript 或日志 |
| 终端 cwd 行为 | 跨命令持久化；传 `workdir=` 或显式 `cd` | 每次 `run_command` 调用都是新 shell 会话且无 `workdir=` 参数；每条命令必须显式写 `cd <worktree> && ...` 或 `-C <worktree>` |
| 长阻塞 / 停止规则 | 只有 `delegate_task` 子代理可执行重复轮询或 `sleep N` | 只有委派的子代理（`invoke_subagent` child）可执行重复轮询或 `sleep N`；不要循环轮询子代理（等待自动唤醒） |

## Hermes Agent 命令

检查可用性：

```bash
hermes plugins show superpowers
```

缺失时安装：

```bash
hermes plugins install obra/superpowers --enable
```

## 运行时 Hook 说明

- 在 Hermes Agent 上，`.hermes-plugin/__init__.py` 会在派发结果轮次注入简短的 `delegate_task` 停止提醒，因为 Hermes 的 `delegate_task` 返回值附带 `live_transcripts_hint`（会诱导长阻塞 `tail -f` 轮询）。
- 在 Google Antigravity 上，v1 不附带 `hooks.json`：Antigravity 原生通过渐进式披露注入完整 `SKILL.md` frontmatter，`invoke_subagent` 不返回 `live_transcripts_hint`，且 hook stdin 载荷不含子代理身份标记（盲目在 `PreToolUse` 拦截 `sleep N` 会误伤允许/要求使用 `sleep N` 的子代理）。

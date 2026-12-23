---
title: Antigravity 插件打包
---

<div align="center">

[English](antigravity-plugin.md) | **中文**

</div>

# Antigravity 插件打包

wiserkit 在 `.hermes-plugin/` 之外同时提供 **Antigravity 原生插件清单** `.antigravity-plugin/plugin.json`。把清单放在 `.antigravity-plugin/` 子目录中，可以让仓库根目录同时作为 Antigravity 插件根，且不影响 Hermes 的插件发现。

## 目录结构不变量

- `.antigravity-plugin/plugin.json` 仅使用 Antigravity 识别的顶层字段：`name`、`displayName`、`version`、`description`、`author`、`homepage`、`repository`、`logo`、`suggestedPrompts` 和 `disabled`。未知顶层字段会被加载器静默丢弃。
- **不在仓库根目录放置 `plugin.json` 或 `plugin.yaml`。** 根目录 `plugin.yaml` 会破坏 Hermes 的原生插件解析器，根目录 `plugin.json` 会把 Hermes 切换到便携 Agent Plugins v1 加载器。
- 由于仓库根目录就是插件根，Antigravity 会自动发现 `skills/` 下的全部技能目录（`auto-fix-git-issue`、`using-attached-locals`、`using-browser-desktop` 和 `using-container`）。本次改动仅适配了 `auto-fix-git-issue`，其余三个技能保持不变。

## 为什么 v1 不提供 `hooks.json`

- Antigravity 原生通过渐进式披露注入完整的 `SKILL.md` frontmatter（`name` 和 `description`），不需要启动引导 hook。
- `invoke_subagent` 在子代理完成后会自动唤醒父会话，不会返回诱导 `tail -f` 轮询的 `live_transcripts_hint`。
- Antigravity 的 hook `stdin` 载荷不含子代理身份标记（不像 Hermes 的 `platform == "subagent"`）。如果在 `PreToolUse` 里盲目拦截 `sleep N`，会误伤允许/要求使用 `sleep N` 轮询的子代理。

如果后续实测确实发现 supervisor 违规轮询，再单独评估通过追踪父/子 `conversationId` 来引入根目录 `hooks.json`。

## 技能适配

`auto-fix-git-issue` 保持核心流水线与宿主无关，把工具/CLI 映射集中在 [`skills/auto-fix-git-issue/references/harness-adapters.zh-CN.md`](../skills/auto-fix-git-issue/references/harness-adapters.zh-CN.md)：

- 通过检查当前会话技能列表（或 Customizations / Marketplace）判断 `superpowers` 是否可用，而不运行 `hermes plugins` 命令。
- 将子代理委派映射到 `invoke_subagent`（`TypeName: "self"`、`Workspace: "inherit"`，在 `Prompt` 中写明 worktree 绝对路径），在交互门期间禁止用 `ask_question` 阻塞提问（gate 通过最终回复正文返回，不用 `send_message` 替代）。
- Resume 时将 `live_transcript` 设为 `null`，并说明每次 `run_command` 都是新 shell 会话且无 `workdir=` 参数。

## 验证

离线门禁（已接入 `tests/run-all.sh`）：

```bash
python3 -m unittest discover -s tests/antigravity -t tests/antigravity -p 'test_*.py' -v
```

当环境安装了 `agy` CLI 时，可运行可选的真实运行时校验：

```bash
agy plugin validate --strict .
```

## 版本管理

`.antigravity-plugin/plugin.json` 与 `.hermes-plugin/plugin.yaml` 一同登记在 `.version-bump.json` 中。使用 `scripts/bump-version.sh <X.Y.Z>`、`--check` 和 `--audit` 保持两份清单同步。

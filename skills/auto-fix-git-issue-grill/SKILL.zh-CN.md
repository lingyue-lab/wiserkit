---
name: auto-fix-git-issue-grill
description: 使用 mattpocock/skills（grill-with-docs、to-spec、to-tickets、implement-spec、tdd、code-review、pr）无人值守地将 GitHub/Gitea Issue（URL 或文本）端到端交付为 PR；仅在 Issue 不完备、材料级缺口、仓库规则限制或无法推导 base branch 时向人类提问。
---

# auto-fix-git-issue-grill

[English](SKILL.md)

基于 [mattpocock/skills](https://github.com/mattpocock/skills) 的无人值守 Issue 到 PR 交付流水线。你作为 supervisor，在常规决策上充当 human partner，使流水线无需停下等待菜单或确认即可端到端跑通。

**组合复用：** 按 [宿主适配器映射](./references/harness-adapters.zh-CN.md) 以名称或路径加载原生 `mattpocock-skills` 技能，不复制、不改写、不内置其文本。

**本地文件模式：** spec 和 tickets 保存在 `<worktree>/.scratch/<slug>/`，不写入真实 Issue Tracker，也不要求目标仓库提前运行 `/setup-matt-pocock-skills`。

## 流程

```text
1. Preflight        check mattpocock-skills + target-repo rules + Issue readiness
2. Worktree         create isolated .worktrees/<branch> (exclude .worktrees & .scratch)
3. Grill & Spec     grilling + domain-modeling -> to-spec -> .scratch/<slug>/spec.md
4. Tickets          to-tickets -> .scratch/<slug>/issues/<NN>-<slug>.md
5. Implement        implement-spec (per-ticket subagents + tdd) -> two-axis code-review -> fix wave
6. PR Delivery      derive base branch -> push -> open PR shaped by pr skill (+ optional comment sync)
```

### 1. 前置检查

按 [宿主适配器映射](./references/harness-adapters.zh-CN.md) 检查 `mattpocock-skills` 是否已提供 `grilling`、`domain-modeling`、`to-spec`、`to-tickets`、`implement-spec`、`tdd`、`code-review` 和 `pr`。若有缺失，停下并引导用户安装或启用。

阅读目标仓库的 `AGENTS.md`、`CONTRIBUTING.md` 和 PR 模板。要求提交前人类 review、人类撰写 PR summary，或禁止 agent 提交 PR 的规则属于硬约束：在启动流水线或创建 PR 前必须先停下询问人类。

按以下五个维度检查 Issue 是否完备：

| 维度 | 通过条件 |
|---|---|
| **目标** | 点名具体变更（建什么、修什么或改什么），不是空泛主题 |
| **意图** | 明确说明原因，或从标题和正文中显而易见 |
| **验收** | 具备可观察的验收标准、复现步骤或预期行为，可推导出明显边界条件 |
| **约束** | 硬限制已写明或可从仓库推导出；等价路线选择不算缺口 |
| **范围** | 聚焦单一变更（或可清晰拆成职责单一的子项） |

任一维度不通过时，在创建 worktree 或开始 grilling 之前先停下，列出具体缺失维度请人类补齐，不靠猜补缺。

### 2. 隔离 worktree

每条流水线在独立的 linked worktree 中执行，主 checkout（`<repo>`）保持在原分支不被修改。

1. 按目标仓库约定（或使用简短清晰的描述名）推导唯一分支名，且本地与远端均不存在同名分支。无法推导或分支已存在时停下问人类。
2. 在不修改已跟踪文件的前提下忽略 `.worktrees/`、`.scratch/` 和 `.leap-aide/`：

```bash
git check-ignore -q .worktrees/ || printf '.worktrees\n' >> "$(git rev-parse --git-common-dir)/info/exclude"
git check-ignore -q .scratch/ || printf '.scratch\n' >> "$(git rev-parse --git-common-dir)/info/exclude"
git check-ignore -q .leap-aide/ || printf '.leap-aide\n' >> "$(git rev-parse --git-common-dir)/info/exclude"
```

3. 创建 worktree：

```bash
git worktree add -b <branch> .worktrees/<branch>
```

4. 创建失败时，带着确切报错和目标路径停下问人类；没有人类明确授权，不得在主 checkout 原地工作。
5. 选一个简短的 `<slug>`（如 `issue-42` 或 kebab-case 摘要），本地流水线产物统一放在 `<worktree>/.scratch/<slug>/`。

### 3. Grill 与 Spec（无人值守）

第 3 步和第 4 步保持在同一个连续上下文窗口中执行（与 `ask-matt` 一致），让 grilling、spec 和 tickets 共享同一套推理。

在 `<worktree>` 中加载并执行 `grilling` 和 `domain-modeling`（即 `grill-with-docs` 背后的两个原语），然后执行 `to-spec`。

- **无人值守裁决：** 仅依据 Issue、代码库、仓库文档（`AGENTS.md`、`GLOSSARY.md`、`docs/adr/`）和已有 Ruling，自行回答每个 frontier 问题、领域建模质询和测试 seam 确认。将非显而易见的裁决按 `Ruling: <decision> — <why>` 记录到 `<repo>/.leap-aide/auto-fix-git-issue-grill/decisions.md`。
- **领域文档：** 当术语或难逆转决策明确时，由 `domain-modeling` 在 `<worktree>` 中按需创建或更新 `GLOSSARY.md` 和 `docs/adr/`。`GLOSSARY.md` 只保留术语，不写实现细节。
- **`to-spec` 本地覆盖：** 将 spec 写入 `<worktree>/.scratch/<slug>/spec.md`，不要发布到 Issue Tracker，也不要打 `ready-for-agent` 标签；跳过 `/setup-matt-pocock-skills` 提示。
- **材料级缺口：** 如果某个决策确实需要人类判断、无法仅从 Issue 和代码库推导，暂停并向人类提一个聚焦问题，把回答记为 Ruling 后恢复。

### 4. Tickets（无人值守）

在同一上下文窗口中，基于 `<worktree>/.scratch/<slug>/spec.md` 加载并执行 `to-tickets`。

- **本地覆盖：** 跳过 `/setup-matt-pocock-skills` 和交互式向用户确认切分（除非存在真正的材料级缺口，否则自行裁决粒度与阻塞边）。
- **输出：** 按 `to-tickets` 的本地 ticket 模板，在 `<worktree>/.scratch/<slug>/issues/<NN>-<slug>.md` 下为每个垂直切片生成一个文件，按依赖顺序从 `01` 编号，并写明 `**Blocked by:**` 边。
- 保持 `.scratch/` 未跟踪、未提交。

### 5. 实现与评审

在 `<worktree>` 中加载并执行 `implement-spec`，把 `<worktree>/.scratch/<slug>/spec.md` 和 `<worktree>/.scratch/<slug>/issues/` 作为 spec 和 ticket 任务图传入（跳过 `/setup-matt-pocock-skills`）。

- 使用 `<branch>` 作为集成分支。
- 每个就绪的 frontier ticket 交给一个全新上下文的 implementer subagent 执行 `tdd`，完成后由 merger subagent 合并到 `<branch>`。
- 所有 ticket 合并后，对 `<branch>` 相对 base 分支执行双轴 `code-review`（Standards + Spec），再派发一个全新 implementer subagent 修复提出的问题并重新验证测试。
- **对 `implement-spec` 的流水线覆盖：**
  - 跳过第 3 步的提前创建 draft PR；PR 在第 6 步、`code-review` 与修复完成后统一创建。
  - 每个 ticket 的子 worktree 只能在合并进 `<branch>` 后清理；主流水线 `<worktree>` 和 `<worktree>/.scratch/<slug>/` 必须保留用于审计。
- **supervisor 防阻塞规则：** supervisor 不得执行重复轮询或 `sleep N`，长阻塞检查只能交给委派的子代理执行。在 shell 不保留 cwd 的宿主上，每条命令前加 `cd <worktree> && ...` 或使用 `-C <worktree>`。
- 如果子代理遇到真正的材料级缺口或无法解决的阻塞，暂停并询问人类后再继续。

### 6. PR 交付

1. 在 `<worktree>` 中确认所有预期变更（包括 `domain-modeling` 产生的 `GLOSSARY.md` / `docs/adr/` 更新）都已提交到 `<branch>`，且没有任何 `.scratch/` 或 `.worktrees/` 文件被暂存或提交。
2. 从 Issue、spec、upstream 或仓库文档（`AGENTS.md`、`CONTRIBUTING.md`、PR 模板）推导 base branch。无法确定时停下问人类，不要静默退回仓库默认分支。
3. 推送 `<branch>` 并创建 PR（GitHub 用 `gh pr create`，Gitea 用 `gt` 或对应 CLI）。
4. 加载 `pr` 技能规范 PR 正文（`Summary`、`Evidence`、`Merge Danger`），包含测试结果和双轴 `code-review` 结论摘要。
5. **可选评论同步：** 当存在 Issue/PR URL 且 CLI（`gh`/`gt`）可用时，在本技能目录下用 `bash scripts/upload_messages` 上传简洁 Ruling 或摘要（Gitea 加 `--type gitea`，默认 GitHub）：

```bash
bash scripts/upload_messages --event triage --issue <issue-url> "Ruling: <decision> — <why>"
bash scripts/upload_messages --event brainstorming_done --issue <issue-url> <spec-summary-file>
bash scripts/upload_messages --event plan_done --issue <issue-url> <tickets-summary-file>
bash scripts/upload_messages --event whole_done --pr <pr-url> <delivery-summary-file>
```

同步评论只放摘要或 Ruling，不要粘贴 spec/ticket 全文、原始对话、diff、测试日志、本地绝对路径或密钥。没有 URL、CLI 不可用或上传失败时，标记为“未同步”并继续，不阻塞流程。

## 何时暂停并询问人类

| 条件 | 处理 |
|---|---|
| 缺少 `mattpocock-skills` 技能 | 停下并告知用户需安装或启用哪个技能/插件 |
| 目标仓库规则禁止自动提 PR | 在启动或创建 PR 前停下询问 |
| Issue 未通过五个完备维度中的任一项 | 停下并列出具体缺失维度 |
| grilling、spec、tickets 或实现中出现材料级缺口 | 提一个聚焦问题，把回答记为 Ruling 后恢复 |
| 无法推导分支名或创建 worktree 失败 | 带着确切报错和目标路径停下 |
| 无法推导 PR 的 base branch | 在推送和创建 PR 前询问 base branch |

其余决策均只基于 Issue、代码库、仓库文档和已有 Ruling 自动裁决。

## 压缩后恢复

按以下顺序从本地文件恢复状态：

1. 通过 `git worktree list` 按 `<branch>` 找到 `<worktree>`。
2. 阅读 `<repo>/.leap-aide/auto-fix-git-issue-grill/decisions.md` 获取已有 Ruling。
3. 阅读 `<worktree>/.scratch/<slug>/spec.md` 和 `<worktree>/.scratch/<slug>/issues/` 确认已完成和剩余 ticket。
4. 运行 `git -C <worktree> log --oneline -n 20` 和 `git -C <worktree> status` 核对分支进度。

## 硬性规则

1. **只在 `<worktree>` 中工作：** 不得修改主 checkout 的工作树或分支。
2. **保留审计产物：** 不得删除主流水线 `<worktree>` 或 `<worktree>/.scratch/<slug>/`。
3. **不绕过 `upload_messages`：** 发同步评论时统一用 `bash scripts/upload_messages`，保留事件标记和密钥拦截。
4. **不把 `.scratch/` 和 `.worktrees/` 纳入 git：** 通过 `.git/info/exclude` 忽略，并在创建 PR 前再次确认。
5. **不在材料级缺口上猜测：** 遇到真实歧义或仓库规则冲突时升级给人类，而不是强行交付。

---
title: 隔离 worktree
---

<div align="center">

[English](isolated-worktree.md) | **中文**

</div>

# 隔离 worktree

属于 `auto-fix-git-issue` 技能。

每条 pipeline 都在自己的 linked worktree 中运行。在 readiness 门通过之后、派发 `superpowers:brainstorming` 之前创建；spec、plan 和 `superpowers:subagent-driven-development`（SDD）都在其中执行。主 checkout 的工作树不会被 pipeline 修改，只存放 `.leap-aide` 运行状态。

## 规则

- 由 supervisor 自己调用 `superpowers:using-git-worktrees` 创建 worktree，不得委派这一步。
- 本技能已预授权创建；`using-git-worktrees` 必须把它当作已声明的偏好，不得再询问人类。
- 每条 pipeline（每个 Issue）一个 worktree。不得复用另一条 pipeline 的 worktree。如果当前会话已处于不属于本 Issue 的 linked worktree 中，覆盖 `using-git-worktrees` 的复用行为：停下来问人类，不得跳过创建。
- 主 checkout 留在原分支。不得在其中运行 spec、plan、实现、测试或提交。
- 创建前先读本指南。具体机制以 `using-git-worktrees` 为准，pipeline 契约以本指南为准。

## 创建

1. 根据 Issue 和目标仓库的贡献文档（`AGENTS.md`、`CONTRIBUTING.md`、PR 模板、现有分支）推导 pipeline 分支名。遵循仓库自己的命名惯例；没有惯例时用简洁的描述性名称。该名称不得已存在于本地或远端。
2. 无法推导名称，或名称已存在时，问人类；不得静默复用或改名。
3. 使用 `git worktree add` fallback 时，将 worktree 目录固定为 `.worktrees/`（不要让 `using-git-worktrees` 选中未忽略的 `worktrees/` 目录并在主 checkout 上修改、提交 `.gitignore`）。创建前确保 `.worktrees/` 已被忽略且不改动被跟踪文件：`git check-ignore -q .worktrees/ || printf '.worktrees\n' >> "$(git rev-parse --git-common-dir)/info/exclude"`。仓库已经忽略时不要重复添加。
4. 调用 `superpowers:using-git-worktrees` 在该分支上创建 worktree。创建机制、分支创建和基线检查由它负责。如果它走原生 worktree 工具而非 `git worktree add`，实际目录可能不在 `.worktrees/` 下（此时第 3 步不生效）——仍需校验实际路径，且不得让工具自动清理该 worktree。
5. SDD 启动时，在 SDD 账本里记录 worktree 的绝对路径。后续 handoff 的 `artifacts.spec` / `artifacts.plan` 也指向其中。

## 各阶段的工作目录

- 每次 dispatch context 的 `repo` 仍是主 checkout。handoff 留在 `<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/...`，worktree 删除后仍可恢复。
- 每次 dispatch context 的 `worktree` 是 pipeline 的 linked worktree，绝不是主 checkout。它与宿主会话的 workspace 不是一回事（例如 Antigravity 的 `Workspace: "inherit"` 仍在 `<repo>` 上，子代理通过显式路径操作 `<worktree>`）。
- 角色与目录：supervisor 在创建 worktree 前以及读写 `.leap-aide/...` 状态时位于 `<repo>`，SDD 与 finishing 在 `<worktree>` 中执行；subagent（`brainstorming`、`writing-plans` 及 SDD 子代理）的代码、spec、plan、测试全部在 `<worktree>` 中执行，只有 gate 模板与 handoff 读写 `<repo>/.leap-aide/...`。
- `spec_out` 和 `plan_out` 位于 `<worktree>/docs/superpowers/specs/` 和 `<worktree>/docs/superpowers/plans/`。
- 从 worktree 中运行 SDD 脚本（`bash <skill-dir>/scripts/sdd-workspace -C <worktree> <plan>`，或先 `cd`）。SDD 账本、brief、report 和 review package 都在 `<worktree>/.superpowers/sdd/` 下。
- 陷阱：`sdd-workspace`、`task-brief`、`review-package` 都按当前 cwd 解析 OUTPUT 目录。过期 cwd（例如 `cd` 进技能目录之后）会把 brief / package 静默写到 worktree 之外——每条命令都要加 `cd <worktree> && ...` 前缀或传 `-C <worktree>`，并确认打印出的输出路径在 `<worktree>/.superpowers/sdd/` 之下。
- finishing 在 worktree 中运行；它的 push + create-PR 选项按设计保留 worktree。

## 校验与恢复

每次派发阶段前、以及压缩恢复后，先证明当前会话在 worktree 中：

```bash
pwd -P
git rev-parse --show-toplevel
GIT_DIR=$(cd "$(git rev-parse --git-dir)" 2>/dev/null && pwd -P)
GIT_COMMON=$(cd "$(git rev-parse --git-common-dir)" 2>/dev/null && pwd -P)
echo "GIT_DIR=$GIT_DIR"
echo "GIT_COMMON=$GIT_COMMON"
git rev-parse --show-superproject-working-tree 2>/dev/null
git branch --show-current
```

`GIT_DIR != GIT_COMMON`（且 `--show-superproject-working-tree` 为空，排除 submodule）用于区分 linked worktree 与主 checkout；`--show-toplevel` 必须等于记录的 worktree 路径，当前分支必须是 pipeline 分支。如果会话在主 checkout（或 submodule 中），先重新进入 worktree；如果 worktree 已不存在，停下来问人类。

压缩恢复后，用 `artifacts.spec` / `artifacts.plan` 中某个目录执行 `git -C <dir> rev-parse --show-toplevel` 恢复 worktree 路径，或用 pipeline 分支过滤 `git worktree list`。`.leap-aide` 仍在主 checkout。

## 失败与人工覆盖

`git worktree add` 被 sandbox 拒绝时，`using-git-worktrees` 会退化为原地工作。本 pipeline 覆盖该 fallback：不得在主 checkout 继续。停下来问人类，并报告具体错误和预期的 worktree 路径。

如果人类明确授权原地工作，把它记录为 Ruling（`Ruling: ... — ...`）并上传到 Issue，然后才能继续。在此之前，不启动任何 brainstorming、plan 或 SDD 派发。

## 交付与保留

pipeline 在 finishing 处总是选择 push + create-PR。`finishing-a-development-branch` 会为 PR 修改保留 worktree，因此交付完成后 worktree 仍在；这是预期行为，不是泄漏。如果 harness 的原生 worktree 工具自带自动清理，也必须覆盖该清理行为，确保交付后 worktree 仍被保留。

SDD 的 final review 正常会用 `rm -rf <workspace>` 删除 plan workspace。本 pipeline 覆盖该行为：`<worktree>/.superpowers/sdd/<plan>/` 保存本地详细审计记录（账本、brief、report、review package），必须保留。不得自动删除，也不要执行 `git clean -fdx`；worktree 同理，不得删除。

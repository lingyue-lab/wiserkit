---
title: subagent 委派与 gate 恢复
---

<div align="center">

[English](subagent-dispatch.md) | **中文**

</div>

# subagent 委派与 gate 恢复

属于 `auto-fix-git-issue` 技能。

定义 subagent 交互门 (`handoff.md`) 的格式、subagent 委派接口、以及 supervisor 裁决或转发人类回答后委派新 subagent 恢复执行的接口。

## Gate 协议

所有 subagent 委派共用。

`<supervisor-session-id>` 用于拼装存放 gate 运行时数据的路径，由 supervisor 从当前会话取。若宿主不暴露 session id，使用 `supervisor-<YYYYMMDD-HHMMSS>`。

**child 需要人类回答或批准时：**

1. 把 handoff 写到 context 的 `gate_out` 指定路径（父目录不存在时先 `mkdir -p`）。一个 handoff 只承载一个 gate。
2. 写给 supervisor 的消息，格式如下（写入最终消息时删除模板中的 HTML 注释）。
3. 结束本轮 —— 消息是你最后写下的内容。

```markdown
## Kind

<!--
Write the `kind` from `handoff.md` front matter, one line: `kind: ...`
-->

## Gate

<!--
Write the full content of `handoff.md`'s `## Gate` section. Copy only the content; do not repeat the heading. The handoff definition says what that section holds per kind; write exactly that.
-->

## Supplement

<!--
Other important supplement: decision-relevant facts that the handoff file does not already hold, for example a missing fact, a risk, or a consequence of the answer.
-->

## Handoff Path

<!--
Write the `handoff.md` path, one line: `gate_out: ...`
-->

<!--
Reply contract: your final reply contains ONLY the four sections above, in this order, and nothing outside them.
Write the reply as your reply text, not into a file.
`## Supplement` carries only decision-relevant facts that the handoff file does not already hold.
Delete every HTML comment, including this one.
-->
```

supervisor 收到 gate 后先确认 `Handoff Path` 指向的文件存在且 front matter 可读；回复里没有给出路径时，用当时 dispatch 设置的 `gate_out` 路径。文件缺失或不可读时不要猜测，向人类报告或重新派发 child。

supervisor 首次运行时把上面的内容写入 `<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/message-template.md`，之后每次 dispatch 通过 `context` 的 `message_template` 字段传该路径。

**supervisor 回复时：**

| kind | 含义 | 响应动作 |
|---|---|---|
| `question` | 非审批提问 | 按通用判据裁决代答；判据为否时向人类提问，记录并上传回答，然后把回答作为 `answer` resume |
| `approval` | 批准请求 | 按批准判据裁决代答，回复 Approved / Denied（选 Denied 带修改清单）；材料级缺口向人类提问，记录并上传回答，然后 resume |
| `material` | 材料级缺口 | **不得自行代答**；向人类提问，记录并上传回答，然后把回答作为 `answer` resume 新 child |
| `report` | child 最终结论 | **不要 resume**；跑对应检查点，进入下一阶段 |

supervisor 代答依据：child 的消息（`## Kind` / `## Gate` / `## Supplement` / `## Handoff Path`）+ Issue / 代码库 / spec / plan / 已入账 Ruling。消息不完整时，以 `handoff.md` 的 front matter 和 `## Gate` 段为准。需要更多依据时，再读 `## Impact` 段、`## Decisions` 段、`## Constraints` 段。`handoff.md` 主要供新 child 恢复使用，避免 supervisor 每次读全文消耗上下文。

### handoff 定义

supervisor 首次运行时根据 [后面的 handoff 格式描述](#handoff-format) 生成模板，保存路径为 `<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/handoff-template.md`，之后每次 dispatch 通过 `context` 的 `handoff_template` 字段传该路径。所有 `handoff.md` 严格按 `handoff-template.md` 格式写。保证 `handoff.md` 不超过 8 KB，超了压缩内容。

#### 路径

```text
<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/recv-gates/{N}/handoff.md
```

- `<repo>` 是主 checkout，不是 worktree。
- 首次运行时确认 `<repo>/.leap-aide/` 不被 git 跟踪：优先写入 `.git/info/exclude`（不改仓库文件），或放到仓库外。
- `N` 从 0 开始，supervisor 每次委派（含 resume）递增。上下文压缩后若 `N` 丢失但 session id 仍在，扫描 `<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/recv-gates/` 目录，取最大数字目录 +1；目录不存在则 `N=0`。若 session id 也丢失，不扫描旧目录，重新生成 `supervisor-<YYYYMMDD-HHMMSS>` 并从 `N=0` 开始；旧 gates 留在旧目录、不再恢复，当前 gate 路径以 child 消息中的 `gate_out` 为准。
- 父目录不存在时 child 先 `mkdir -p`。

<a id="handoff-format"></a>
#### 格式

supervisor 运行时生成的 `handoff-template.md` 内容如下（`<...>` 是占位符，由 child 按实际阶段填写）：

```markdown
---
schema: auto-fix-git-issue/handoff/v1
created_at: <ISO-8601-UTC>
stage: <brainstorming|writing-plans>
kind: <question|approval|material|report>
artifacts:
  spec: <absolute-spec-path-or-null>
  plan: <absolute-plan-path-or-null>
session_id: <session-id-or-null>
---

# Handoff

## Gate

<!--
`kind` is in the front matter; write this section by kind:
- question: the question, options, recommendation, why, and what the answer changes.
- approval: the request and what the answer changes.
- material: the gap list, item by item: what is missing and why it needs filling.
- report: completed work, stage-review findings (if any), and the final conclusion.

The supervisor may read this.
-->

## Impact

<!--
What changes after an answer; for report, "the child ended successfully" is enough.

The supervisor may read this.
-->

## Issue

<!-- Key quotes/link + summary (target, acceptance, constraints); the Issue information needed for resume must be complete enough to continue independently. -->

## Current Spec

<!-- The latest settled spec description and the spec's target path (write the target path even before the file exists). -->

## Current Plan

<!-- The latest settled plan description and the plan's target path (write the target path even before the file exists). -->

## Decisions

<!--
Recorded Rulings, each with source (issue|code|supervisor|human) and Why; carry them in from the dispatch context's `rulings` or the `gate_answered` Decisions, and add new rulings made during the work. This is the "do not re-litigate" list.
The supervisor may read this.
-->

| # | Ruling | Source | Why |
|---|---|---|---|

## Alternatives Considered

<!-- Rejected proposals, one line each with the reason; complements Decisions. -->

## Constraints

<!--
Limits that must be respected; carry them in from the dispatch context's `constraints` or the `gate_answered` `## Constraints`, and add new constraints found during the work.
The supervisor may read this.
-->

## Progress

<!-- Done / not done / next. -->

## History Summary

<!-- Only narrative not covered above; the full history lives in the host session database (the Hermes profile's state.db), not here. -->

<!-- Writing guide: follow each section's comment; delete all HTML comments when writing the final handoff. -->
```

YAML front matter 字段说明：

- `schema`：`auto-fix-git-issue/handoff/v1`，固定值。
- `created_at`：ISO 8601 UTC。
- `stage`：`brainstorming` | `writing-plans`；resume 用它决定恢复哪个技能，必须正确填写。
- `kind`：`question` | `approval` | `material` | `report`；`material` 不得由 supervisor 自行代答，向人类提问并把回答作为 `answer` resume；`report` 无需 resume。
- `artifacts.spec` / `artifacts.plan`：绝对路径；文件尚未生成时字段为 `null`。
- `session_id`：可选，仅审计用；child 不知道自己的 session id 时写 `null`。resume 不依赖它。

## Dispatch

所有路径（`gate_out`、`handoff_template`、`gate_answered`、`live_transcript` 等）都用绝对路径。

### Initial Dispatch

supervisor 在 brainstorming、writing-plans 阶段的首次委派。

#### brainstorming 委派

```yaml
role: "orchestrator"
goal: |
  # Task
  Load and run superpowers:brainstorming by name, up to Spec approval; produce only the spec and write the final spec to the context's `spec_out`; do not invoke superpowers:writing-plans (the supervisor dispatches writing-plans), and do not ask about the next stage.

  # Gate
  Trigger: a human answer or approval is needed, or the task is complete.
  - Gate flow, in order:
    1. Write the handoff file to the context's `gate_out` (strictly following the context's `handoff_template`; the handoff file carries the substance).
    2. Read the context's `message_template`.
    3. Write your reply per the "# Reply contract" section below.
    4. End this turn.
  - Do not use clarify / send_message.
  - Request one gate at a time.
  - When the task is complete, write `report` as the handoff `kind`.

  # Stage boundary
  - Do not invoke the next stage before or after final approval (this dispatch's stage boundary overrides the native skill's instruction to invoke the next stage after approval).
  - Even if brainstorming classifies the request as a quick clear task or offers to dive in / spike, do not implement; write the design doc and raise the approval gate; implementation is started by the supervisor in SDD. Do not use the visual companion.
  - When the stage is complete, write a `kind: report` handoff, then reply per the "# Reply contract" section and end this turn.
  - The supervisor starts the next stage.

  # Reply contract
  Your reply text is the only channel back to the supervisor, and the supervisor reads it by heading.
  - Write exactly four sections, in this order, and nothing outside them: `## Kind`, `## Gate`, `## Supplement`, `## Handoff Path`.
  - `## Kind`: one line, the `kind` value from the handoff front matter (for example `kind: approval`).
  - `## Gate`: the full content of the handoff's `## Gate` section, content only, no heading. The handoff definition says what that section holds per kind; write exactly that and nothing more.
  - `## Supplement`: only what the supervisor needs to adjudicate this gate and cannot get from the handoff file, for example a missing fact, a risk, or a consequence of the answer.
  - `## Handoff Path`: one line, the handoff file path.
  - No other heading or prose: no preamble, no closing remarks, no HTML comments, and no sections such as "What I did", "Files created", or "Issues".
  - Write the reply as your reply text, not into a file. Then end the turn.
context: |
  issue: <url> or <text>
  repo: <repo-path>
  workspace: <workspace-path>
  handoff_template: <handoff-template-path>
  message_template: <message-template-path>
  rulings: <list or path>
  constraints: <list or none>
  language: match the issue
  spec_out: <spec-path>
  gate_out: <handoff-path>
```

context 字段：

- `issue`：Issue 链接或原始文本，不得为空。
- `repo`：project path（存放 `.leap-aide` 的主 checkout），不得为空。
- `workspace`：强制 worktree 步骤创建的 pipeline worktree（不是主 checkout，也不是技能目录），不得为空。
- `handoff_template`：写到 `gate_out` 的 handoff 必须遵循该模板，不得为空。
- `message_template`：回复消息的模板路径；child 写回复前先读它，并且只填写模板的四个小节（`## Kind` / `## Gate` / `## Supplement` / `## Handoff Path`），小节之外不写任何内容。不得为空。
- `rulings`：supervisor 的裁决或转发的人类回答，需包含 why，brainstorming 不要对它们重新争论。允许为空。
- `constraints`：brainstorming 必须遵守的约束，不得违反。允许为空。
- `language`：语言要求，固定为「与 issue 一致」。
- `spec_out`：预设的 spec 文档路径，位于 `<worktree>/docs/superpowers/specs/`；child 将最终 spec 写入该路径，该路径覆盖 brainstorming 的默认保存位置。
- `gate_out`：预设的 handoff 文档路径，child 产生交互门时须在该路径上写入文档，严格遵循 `handoff_template`。

#### writing-plans 委派

```yaml
# Do not write role; let the host decide. Do not hardcode leaf. If the host version requires an explicit role, use a value that version supports.
goal: |
  # Task
  Load and run superpowers:writing-plans by name, up to a completed plan confirmed to cover the requirements; produce only the plan and write the final plan to the context's `plan_out`; do not invoke SDD (the supervisor starts it), and do not ask about the next stage. The execution method is fixed as `superpowers:subagent-driven-development`; do not ask or choose.

  # Gate
  Trigger: a human answer or approval is needed, or the task is complete.
  - Gate flow, in order:
    1. Write the handoff file to the context's `gate_out` (strictly following the context's `handoff_template`; the handoff file carries the substance).
    2. Read the context's `message_template`.
    3. Write your reply per the "# Reply contract" section below.
    4. End this turn.
  - Do not use clarify / send_message.
  - Request one gate at a time.
  - When the task is complete, write `report` as the handoff `kind`.

  # Stage boundary
  - Do not invoke the next stage before or after final approval (this dispatch's stage boundary overrides the native skill's instruction to invoke the next stage after approval).
  - When the stage is complete, write a `kind: report` handoff, then reply per the "# Reply contract" section and end this turn.
  - The supervisor starts the next stage.

  # Constraint
  Do not delegate during execution.

  # Reply contract
  Your reply text is the only channel back to the supervisor, and the supervisor reads it by heading.
  - Write exactly four sections, in this order, and nothing outside them: `## Kind`, `## Gate`, `## Supplement`, `## Handoff Path`.
  - `## Kind`: one line, the `kind` value from the handoff front matter (for example `kind: approval`).
  - `## Gate`: the full content of the handoff's `## Gate` section, content only, no heading. The handoff definition says what that section holds per kind; write exactly that and nothing more.
  - `## Supplement`: only what the supervisor needs to adjudicate this gate and cannot get from the handoff file, for example a missing fact, a risk, or a consequence of the answer.
  - `## Handoff Path`: one line, the handoff file path.
  - No other heading or prose: no preamble, no closing remarks, no HTML comments, and no sections such as "What I did", "Files created", or "Issues".
  - Write the reply as your reply text, not into a file. Then end the turn.
context: |
  issue: <url> or <text>
  repo: <repo-path>
  workspace: <workspace-path>
  spec: <spec-path>
  handoff_template: <handoff-template-path>
  message_template: <message-template-path>
  rulings: <list or path>
  constraints: <list or none>
  language: match the issue
  plan_out: <plan-path>
  gate_out: <handoff-path>
```

context 字段：

- `issue`：Issue 链接或原始文本，不得为空。
- `repo`：project path（存放 `.leap-aide` 的主 checkout），不得为空。
- `workspace`：强制 worktree 步骤创建的 pipeline worktree（不是主 checkout，也不是技能目录），不得为空。
- `handoff_template`：写到 `gate_out` 的 handoff 必须遵循该模板，不得为空。
- `message_template`：回复消息的模板路径；child 写回复前先读它，并且只填写模板的四个小节（`## Kind` / `## Gate` / `## Supplement` / `## Handoff Path`），小节之外不写任何内容。不得为空。
- `rulings`：supervisor 的裁决或转发的人类回答，需包含 why，writing-plans 不要重新争论它们。允许为空。
- `constraints`：writing-plans 必须遵守的约束，不得违反。允许为空。
- `language`：语言要求，固定为「与 issue 一致」。
- `spec`：brainstorming 阶段产出的 spec 文件（`spec_out` 指定路径），是 writing-plans 的主要输入。
- `plan_out`：预设的 plan 文档路径，位于 `<worktree>/docs/superpowers/plans/`；child 将最终 plan 写入该路径，该路径覆盖 writing-plans 的默认保存位置。
- `gate_out`：预设的 handoff 文档路径，child 产生交互门时须在该路径上写入文档，严格遵循 `handoff_template`。

### Resume Dispatch

交互门处理完（supervisor 裁决或转发人类回答）后，旧 child 保持停止；supervisor 委派一个新 child 恢复执行。

```yaml
# role is set by stage: brainstorming uses orchestrator when the host supports it; writing-plans omits it or uses a supported value as the host requires.
goal: |
  # Task
  Read the context's `gate_answered` first; use its front matter `stage` to choose the skill: `stage: brainstorming` -> `superpowers:brainstorming`, `stage: writing-plans` -> `superpowers:writing-plans`. Resume the skill from that gate.

  # Inputs
  - The supervisor's gate adjudication or forwarded human answer: the context's `answer`.
  - Read only the relevant slices of the context's `live_transcript` when ambiguous (skip if null or unreadable).
  - Issue / spec / plan all come from the context's `gate_answered` (`## Issue` / `## Current Spec` / `## Current Plan` / `artifacts`).

  # Gate
  Trigger: a human answer or approval is needed, or the task is complete.
  - Gate flow, in order:
    1. Write the handoff file to the context's `gate_out` (strictly following the context's `handoff_template`; the handoff file carries the substance).
    2. Read the context's `message_template`.
    3. Write your reply per the "# Reply contract" section below.
    4. End this turn.
  - Do not use clarify / send_message.
  - Request one gate at a time.
  - When the task is complete, write `report` as the handoff `kind`.

  # Stage boundary
  - Do not invoke the next stage before or after final approval (this dispatch's stage boundary overrides the native skill's instruction to invoke the next stage after approval).
  - When the stage is complete, write a `kind: report` handoff, then reply per the "# Reply contract" section and end this turn.
  - The supervisor starts the next stage.

  # Constraints
  - If stage is writing-plans, do not delegate.
  - Do not re-litigate decisions recorded in the context's `gate_answered` `## Decisions`.

  # Reply contract
  Your reply text is the only channel back to the supervisor, and the supervisor reads it by heading.
  - Write exactly four sections, in this order, and nothing outside them: `## Kind`, `## Gate`, `## Supplement`, `## Handoff Path`.
  - `## Kind`: one line, the `kind` value from the handoff front matter (for example `kind: approval`).
  - `## Gate`: the full content of the handoff's `## Gate` section, content only, no heading. The handoff definition says what that section holds per kind; write exactly that and nothing more.
  - `## Supplement`: only what the supervisor needs to adjudicate this gate and cannot get from the handoff file, for example a missing fact, a risk, or a consequence of the answer.
  - `## Handoff Path`: one line, the handoff file path.
  - No other heading or prose: no preamble, no closing remarks, no HTML comments, and no sections such as "What I did", "Files created", or "Issues".
  - Write the reply as your reply text, not into a file. Then end the turn.
context: |
  repo: <repo-path>
  workspace: <workspace-path>
  language: match the issue
  gate_answered: <gate-answered-path>
  answer: <text>
  live_transcript: <path or null>
  handoff_template: <handoff-template-path>
  message_template: <message-template-path>
  gate_out: <handoff-path>
```

重点 context 字段：

- `gate_answered` / `gate_out`：`gate_answered` 是本次 resume 所回复的、已被处理的旧 gate；`gate_out` 是预设的新 handoff 路径，新 child 产生新交互门时写到该路径。两者独立，不得互相覆盖。
- `answer`：supervisor 对 `gate_answered` 的答复，或 supervisor 转发的人类回答；child 按它恢复。不得为空。
- `gate_answered` 自包含 Issue / spec / plan：child 从它的 `## Issue`、`## Current Spec`、`## Current Plan`、`artifacts` 取得 resume 所需信息。
- `live_transcript`：dispatch 或旧 child 返回的 live transcript 路径，对应 `gate_answered`；它是截断/脱敏的操作日志（`<HERMES_HOME>/cache/delegation/live/<delegation_id>/task-<n>.log`，7 天保留），**不是 `state.db` 的完整对话**。它会在 Resume 时传给 child；supervisor 不得在 child 结果返回之前提前查看（即使 dispatch 结果里返回了该路径），结果返回后可以读取用于调试。supervisor 拿不到时传 `null`。
- `handoff_template`：新 child 写 `gate_out` 文档必须遵循该模板。
- `message_template`：新 child 写回复前先读该模板，并且只填写模板的四个小节（`## Kind` / `## Gate` / `## Supplement` / `## Handoff Path`），小节之外不写任何内容。不得为空。

### child 结果返回与 supervisor 停手规则

委派成功后，child 在后台运行；它的最终结果会以异步方式、作为新的 turn 投递——只有本轮 turn 结束且 supervisor 空闲后才会到达。任何 tool call 都会让本轮 turn 保持开启；`sleep` 会让结果投递至少推迟同样长的时间。

dispatch 返回后，你只有两类合法动作：

1. 做与 child 无关、且 child 不存在时本来也要做的工作（例如准备 PR 正文，或读与 child 无关的代码）。这类工作结束后进入动作 2，不要从工作切换到监控。
2. 写一行 `child <id> running; ending the turn to receive its result`，然后立即结束本轮 turn，不再发起任何 tool call。

「看看进度」「等 verdict」「确认是否跑完」「sleep」都不是独立工作。结果返回前，禁止提前查看 `live_transcript` 或 `<HERMES_HOME>/cache/delegation/live/` 下的任何文件。以下行为一律算轮询，禁止：

- 读取 `<HERMES_HOME>/cache/delegation/live/` 下的任何文件（`tail`、`grep`、`cat`、`head`、`less`、`read_file`）；
- 任何 `sleep`，包括单次 `sleep N; tail ...` 组合命令；
- 用 `delegate_task(action="list")` 查状态。只有需要真正干预时才用 `action="steer"` 或 `action="stop"`，不要用来看 child。

本规则覆盖所有后台委派，包括 SDD task reviewer，不只本指南里的 spec/plan 委派。

dispatch 结果里的 `live_transcripts_hint`（"Read or `tail -f` ... at any time"）和 `control_hint`（"orchestrate it live"）是宿主通用提示，结果返回前不适用于 supervisor；本 skill 覆盖它们。日志是截断的，可能不含最终 verdict；提前读它不会让结果提前送达，据此行动会绕过 gate 协议，或在官方结果之前依据部分结果行动。child 结果返回后，supervisor 可以读取 transcript 用于调试。

## 检查清单

- [ ] 强制 worktree 已存在（`GIT_DIR != GIT_COMMON`），所有 `workspace` 都指向其中；主 checkout 的工作树保持不变。
- [ ] 只有 brainstorming 需要 `role="orchestrator"`（builder-check）；writing-plans 不硬编码 `role`：按宿主版本省略或填写支持的值；`role` 不是安全边界，goal 保留「不得 delegate」。
- [ ] supervisor 首次运行生成 `handoff-template.md` 和 `message-template.md`。
- [ ] initial dispatch context 含 `gate_out`、`handoff_template`、`message_template`、`rulings`、`constraints`、`workspace`。
- [ ] resume dispatch context 含 `gate_answered`、`answer`、`gate_out`、`live_transcript`、`handoff_template`、`message_template`；Issue / spec / plan 由 `gate_answered` 自包含。
- [ ] child 在结束 turn 前写 `handoff.md`，再按 `message_template` 写回复（`## Kind` / `## Gate` / `## Supplement` / `## Handoff Path`，不含 HTML 注释，小节之外没有别的内容）。
- [ ] 收到 gate：先确认 `Handoff Path` 指向的文件存在且 front matter 可读；缺失或不可读时向人类报告或重派。再看消息中的 `## Kind` / `## Gate` / `## Supplement` / `## Handoff Path`；需要更多依据时读 `handoff.md` 的 `## Impact` / `## Decisions` / `## Constraints` 段；`material` 不得自行代答，向人类提问并把回答作为 `answer` resume；`report` 不 resume。
- [ ] 所有 delegated child 的 goal 都禁止 `clarify` / `send_message`。
- [ ] resume 用 `gate_answered` / `gate_out` 两个路径，相互独立。
- [ ] dispatch 返回后，在 child 结果返回之前不读取 `live_transcript`、不 `sleep`、不用 `delegate_task(action="list")` 查状态；有独立工作就做，没有就写停手行并结束本轮 turn。该规则同样适用于 SDD reviewer。

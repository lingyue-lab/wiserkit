---
title: Subagent delegation and gate resume
---

<div align="center">

**English** | [中文](subagent-dispatch.zh-CN.md)

</div>

# Subagent delegation and gate resume

Part of the `auto-fix-git-issue` skill.

Defines the subagent interaction gate (`handoff.md`) format, the subagent delegation interface, and how the supervisor dispatches a fresh subagent after adjudicating a gate or forwarding a human answer.

## Gate protocol

Shared by all subagent dispatches.

`<supervisor-session-id>` is used to build the paths for gate runtime data; the supervisor takes it from the current session. If the harness does not expose a session id, use `supervisor-<YYYYMMDD-HHMMSS>`.

**When a child needs a human answer or approval:**

1. Write the handoff to the path in the context's `gate_out` (create the parent directory with `mkdir -p` if needed). One handoff carries one gate.
2. Write the message to the supervisor in this format (delete the template's HTML comments in the final message).
3. End this turn — the message is the last thing you write.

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

On receiving a gate, the supervisor first verifies that the file at `Handoff Path` exists and its front matter is readable; if the reply names no path, use the `gate_out` path set at dispatch time. If the file is missing or unreadable, do not guess — report to the human or re-dispatch the child.

On first run, the supervisor writes the above to `<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/message-template.md`, then passes that path as `message_template` in every dispatch context.

**When the supervisor replies:**

| kind | Meaning | Action |
|---|---|---|
| `question` | Non-approval question | Adjudicate under the general criteria; if a criterion is no, ask the human, record and upload the answer, then resume with the answer as `answer` |
| `approval` | Approval request | Adjudicate under the approval criteria; reply Approved / Denied (Denied includes a fix list); for a material gap ask the human, record and upload the answer, then resume |
| `material` | Material gap | **Do not self-answer**; ask the human, record and upload the answer, then resume a new child with the answer as `answer` |
| `report` | Child's final conclusion | **Do not resume**; run the matching checkpoint and proceed to the next stage |

The supervisor's basis: the child's message (`## Kind` / `## Gate` / `## Supplement` / `## Handoff Path`) + Issue / codebase / spec / plan / recorded Rulings. If the message is incomplete, use `handoff.md`'s front matter and `## Gate` section. If more basis is needed, read `## Impact`, `## Decisions`, and `## Constraints`. `handoff.md` is mainly for the new child to resume; the supervisor does not read the whole file every time to save context.

### handoff definition

On first run, the supervisor generates a template from the [handoff format description](#handoff-format) below and saves it at `<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/handoff-template.md`; every dispatch then passes that path as `handoff_template`. Every `handoff.md` must follow `handoff-template.md` exactly. Keep `handoff.md` under 8 KB; compress the content if it grows.

#### Path

```text
<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/recv-gates/{N}/handoff.md
```

- `<repo>` is the main checkout, not the worktree.
- On first run, ensure `<repo>/.leap-aide/` is not tracked by git: prefer adding it to `.git/info/exclude` (without changing repository files), or keep it outside the repository.
- `N` starts at 0 and increments on every dispatch (including resume). If `N` is lost after compaction but the session id is known, scan `<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/recv-gates/` and take the largest numeric directory + 1; if the directory does not exist, `N=0`. If the session id is also lost, do not scan old directories; regenerate `supervisor-<YYYYMMDD-HHMMSS>` and start at `N=0`; old gates stay in the old directory and are not recovered; the current gate path is the child message's `gate_out`.
- The child creates the parent directory with `mkdir -p` if needed.

<a id="handoff-format"></a>
#### Format

The `handoff-template.md` the supervisor generates at runtime has this content (`<...>` are placeholders the child fills for the actual stage):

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

YAML front matter fields:

- `schema`: `auto-fix-git-issue/handoff/v1`, fixed.
- `created_at`: ISO 8601 UTC.
- `stage`: `brainstorming` | `writing-plans`; resume uses it to choose the skill; must be correct.
- `kind`: `question` | `approval` | `material` | `report`; `material` must not be self-answered by the supervisor; ask the human and resume with the answer as `answer`; `report` needs no resume.
- `artifacts.spec` / `artifacts.plan`: absolute paths; `null` until the file exists.
- `session_id`: optional, audit only; write `null` when the child does not know its session id. Resume does not depend on it.

## Dispatch

All paths (`gate_out`, `handoff_template`, `gate_answered`, `live_transcript`, etc.) use absolute paths.

### Initial Dispatch

The supervisor's first dispatch for the brainstorming and writing-plans stages.

#### brainstorming dispatch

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

Context fields:

- `issue`: Issue link or raw text; must not be empty.
- `repo`: project path (the main checkout that holds `.leap-aide`); must not be empty.
- `workspace`: the pipeline worktree created by the mandatory worktree step (never the main checkout or the skill directory); must not be empty.
- `handoff_template`: the handoff written to `gate_out` must follow this template; must not be empty.
- `message_template`: the reply message template path; the child reads it before writing the reply and fills exactly its four sections (`## Kind` / `## Gate` / `## Supplement` / `## Handoff Path`), with nothing outside them. Must not be empty.
- `rulings`: the supervisor's rulings or forwarded human answers, with why; brainstorming must not re-litigate them. May be empty.
- `constraints`: constraints brainstorming must respect; must not be violated. May be empty.
- `language`: language requirement, fixed to "match the issue".
- `spec_out`: the pre-set spec document path under `<worktree>/docs/superpowers/specs/`; the child writes the final spec there, and this path overrides brainstorming's default location.
- `gate_out`: the pre-set handoff document path; the child writes the handoff there when an interaction gate arises, strictly following `handoff_template`.

#### writing-plans dispatch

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

Context fields:

- `issue`: Issue link or raw text; must not be empty.
- `repo`: project path (the main checkout that holds `.leap-aide`); must not be empty.
- `workspace`: the pipeline worktree created by the mandatory worktree step (never the main checkout or the skill directory); must not be empty.
- `handoff_template`: the handoff written to `gate_out` must follow this template; must not be empty.
- `message_template`: the reply message template path; the child reads it before writing the reply and fills exactly its four sections (`## Kind` / `## Gate` / `## Supplement` / `## Handoff Path`), with nothing outside them. Must not be empty.
- `rulings`: the supervisor's rulings or forwarded human answers, with why; writing-plans must not re-litigate them. May be empty.
- `constraints`: constraints writing-plans must respect; must not be violated. May be empty.
- `language`: language requirement, fixed to "match the issue".
- `spec`: the spec file produced by brainstorming (the path set by `spec_out`), the main input for writing-plans.
- `plan_out`: the pre-set plan document path under `<worktree>/docs/superpowers/plans/`; the child writes the final plan there, and this path overrides writing-plans' default location.
- `gate_out`: the pre-set handoff document path; the child writes the handoff there when an interaction gate arises, strictly following `handoff_template`.

### Resume Dispatch

After a gate is handled (supervisor adjudication or forwarded human answer), the old child stays stopped; the supervisor dispatches a new child to resume.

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

Key context fields:

- `gate_answered` / `gate_out`: `gate_answered` is the handled old gate this resume answers; `gate_out` is the pre-set new handoff path where the new child writes when a new interaction gate arises. They are independent; never overwrite each other.
- `answer`: the supervisor's answer to `gate_answered`, or the forwarded human answer; the child resumes from it. Must not be empty.
- `gate_answered` is self-contained for Issue / spec / plan: the child gets `## Issue`, `## Current Spec`, `## Current Plan`, and `artifacts` from it.
- `live_transcript`: the live transcript path returned by the dispatch or the old child, corresponding to `gate_answered`; it is a truncated/redacted operational log (`<HERMES_HOME>/cache/delegation/live/<delegation_id>/task-<n>.log`, retained 7 days), **not the full conversation in `state.db`**. It is passed to the Resume child; the supervisor must not read it before the child's result arrives (even though the dispatch result returns the path), and may read it for debugging after that. Pass `null` when the supervisor does not have it.
- `handoff_template`: the new child's `gate_out` handoff must follow this template.
- `message_template`: the new child reads this template before writing the reply and fills exactly its four sections (`## Kind` / `## Gate` / `## Supplement` / `## Handoff Path`), with nothing outside them. Must not be empty.

### Child result delivery and supervisor stop rule

After a successful dispatch, the child runs in the background; its final result is delivered asynchronously, as a new turn, only after this turn ends and the supervisor is idle. Every tool call keeps the turn open; a `sleep` delays delivery by at least that long.

After the dispatch returns, you have exactly two kinds of legal action:

1. Do work that is unrelated to the child and would still be needed if the child did not exist (for example, prepare the PR body, or read code unrelated to the child). When that work ends, go to action 2; do not transition from work to monitoring.
2. Write one line — `child <id> running; ending the turn to receive its result` — and end the turn immediately, without another tool call.

"Check progress", "wait for the verdict", "see whether it finished", and "sleep" are not independent work. Before the result arrives, do not read or poll `live_transcript` or any file under `<HERMES_HOME>/cache/delegation/live/`; all of the following are polling and are forbidden:

- reading any file under `<HERMES_HOME>/cache/delegation/live/` (`tail`, `grep`, `cat`, `head`, `less`, `read_file`);
- any `sleep`, including a single `sleep N; tail ...` compound command;
- `delegate_task(action="list")` to check status. Use `action="steer"` or `action="stop"` only for a real intervention, never to watch the child.

This rule covers every background dispatch, including SDD task reviewers — not only the spec/plan dispatches in this guide.

The dispatch result's `live_transcripts_hint` ("Read or `tail -f` ... at any time") and `control_hint` ("orchestrate it live") are host-generic and do not apply to the supervisor before the result arrives; this skill overrides them. The transcript is truncated and may not contain the final verdict; reading it early does not deliver the result, and acting on it bypasses the gate protocol or acts on a partial result before the official one. After the child's result has been delivered, the supervisor may read the transcript for debugging.

## Checklist

- [ ] The mandatory worktree exists (`GIT_DIR != GIT_COMMON`) and every `workspace` points into it; the main checkout's working tree stays untouched.
- [ ] Only brainstorming needs `role="orchestrator"` (builder-check); writing-plans does not hardcode `role`: omit it or use a supported value as the host version requires; `role` is not a security boundary, and the goal keeps "do not delegate".
- [ ] The supervisor generates `handoff-template.md` and `message-template.md` on first run.
- [ ] The initial dispatch context contains `gate_out`, `handoff_template`, `message_template`, `rulings`, `constraints`, and `workspace`.
- [ ] The resume dispatch context contains `gate_answered`, `answer`, `gate_out`, `live_transcript`, `handoff_template`, and `message_template`; Issue / spec / plan are self-contained in `gate_answered`.
- [ ] The child writes `handoff.md` before ending the turn, then writes the reply per `message_template` (`## Kind` / `## Gate` / `## Supplement` / `## Handoff Path`, without HTML comments, nothing outside them).
- [ ] On a gate: first verify the file at `Handoff Path` exists and its front matter is readable; if missing or unreadable, report to the human or re-dispatch. Then read the message's `## Kind` / `## Gate` / `## Supplement` / `## Handoff Path`; for more basis, read the `handoff.md` `## Impact` / `## Decisions` / `## Constraints` sections; `material` must not be self-answered — ask the human and resume with the answer as `answer`; `report` is not resumed.
- [ ] All delegated children's goals forbid `clarify` / `send_message`.
- [ ] Resume uses separate `gate_answered` / `gate_out` paths, independent of each other.
- [ ] After the dispatch returns, do not read `live_transcript`, `sleep`, or call `delegate_task(action="list")` before the child's result arrives; do independent work or write the stop line and end the turn. This applies to SDD reviewers too.

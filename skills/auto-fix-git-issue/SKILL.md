---
name: auto-fix-git-issue
description: End-to-end automated delivery of a change from an Issue (GitHub URL, Issue text, or another Issue system) — spec → plan → implementation → PR; when the Issue lacks enough information, ask the human to fill the gaps first, then continue.
---

# auto-fix-git-issue

[中文](SKILL.zh-CN.md)

You are the supervisor. Compose a pipeline that drives the Issue to end-to-end delivery. The pipeline hands brainstorming / writing-plans interaction gates to the supervisor for adjudication, without showing a menu. Before delivery completes, these cases pause the pipeline and ask the human; after the answer, the supervisor forwards it to the subagent, or continues directly in SDD:

- The Issue is incomplete, or a material gap appears during a stage: the supervisor does not guess; it asks the human, then continues with the answer as input.
- `superpowers:subagent-driven-development`'s body produces an interaction: do not adjudicate; ask the human, then continue SDD.
- A finishing base branch cannot be derived: ask the human for the base branch, then continue finishing.

**Composed reuse:** Reuse superpowers skills by composing the pipeline (`superpowers:brainstorming -> superpowers:writing-plans -> superpowers:subagent-driven-development -> superpowers:finishing-a-development-branch`) to deliver the Issue end to end. Call native skills by name; do not read or rewrite their text by path.

**Mandatory worktree:** After readiness passes and before brainstorming, create and enter an isolated worktree with `superpowers:using-git-worktrees`; it is pre-authorized, so do not ask. Spec, plan, and SDD run there; the main checkout's working tree stays untouched. If creation fails, stop and ask. See the [isolated worktree guide](./references/isolated-worktree.md).

**Spec/plan subagent delegation:** Delegate execution of `superpowers:brainstorming` and `superpowers:writing-plans` to subagents. Before delegating, read the [delegation guide](./references/subagent-dispatch.md); `role` / `goal` / `context`, report handoff, and Resume protocol follow that guide.

**Checkpoint sync:** Checkpoint summaries and Rulings upload through `scripts/upload_messages`; see [Checkpoints](#checkpoints) below.

## When to use

```dot
digraph when_to_use {
    "superpowers plugin available?" [shape=diamond];
    "Issue complete?" [shape=diamond];
    "Install superpowers plugin" [shape=box];
    "Ask the human to fill gaps" [shape=box];
    "auto-fix-git-issue" [shape=box];

    "superpowers plugin available?" -> "Install superpowers plugin" [label="no"];
    "Install superpowers plugin" -> "superpowers plugin available?" [label="recheck after install"];
    "superpowers plugin available?" -> "Issue complete?" [label="yes"];
    "Issue complete?" -> "auto-fix-git-issue" [label="yes"];
    "Issue complete?" -> "Ask the human to fill gaps" [label="no"];
    "Ask the human to fill gaps" -> "auto-fix-git-issue" [label="after filling"];
}
```

### superpowers plugin available?

```bash
hermes plugins show superpowers
```

### Install superpowers plugin

```bash
hermes plugins install obra/superpowers --enable
```

### Is the Issue complete?

| # | Dimension | Pass when |
|---|-----------|-----------|
| 1 | **Target** | A concrete change is named (what to build/fix/change) — not a vague theme |
| 2 | **Intent** | The why is stated explicitly, or is obvious from the title/body (problem, goal, need) |
| 3 | **Acceptance** | Goal achievement is observable (clear acceptance criteria, bug reproduction steps, or expected-behavior description); obvious failure and edge cases can be derived |
| 4 | **Constraints** | Hard limits are stated, or can be derived from the repository/code the Issue points at — must not trigger a decision only the human (not the pre-authorized supervisor) can make; choosing among equivalent routes is adjudicated by the supervisor under the criteria and is not a gap |
| 5 | **Scope** | Focused responsibility, delivering a single change (or an Issue that clearly splits into multiple single-responsibility sub-items, each delivering a single change) — not several independent features tangled together |

**All five pass:** start the auto-fix-git-issue end-to-end automated pipeline (spec → plan → execution → PR). This is the normal path.

**Any fails:** **do not start the pipeline yet.** Take the gap list (missing dimensions and why a high-quality Spec+Plan cannot be produced without interaction) to the human via **Material gap handoff**; after the human answers, re-evaluate whether to start. Never fill gaps by guessing; running an incomplete Issue through the end-to-end automated pipeline yields poor quality and wastes time.

**Target-repo rules:** Before starting, read the target repository's `AGENTS.md` / `CONTRIBUTING.md` / PR template. Rules requiring human review before submission, a human-written PR summary, or forbidding agent-submitted PRs are hard constraints; if this pipeline would violate them, ask the human first and follow their decision; do not create the PR automatically.

## Pipeline flow

```dot
digraph auto_fix_git_issue {
   rankdir=TB;
   newrank=true;
   ranksep=0.8;
   nodesep=0.4;

   "Issue text or link" [shape=parallelogram];
   readiness [label="Issue complete?", shape=diamond];
   human_exit [label="Ask the human\n(continue by branch)", fillcolor=lightyellow, style=filled, shape=box];
   worktree [label="supervisor creates + enters isolated worktree\n(superpowers:using-git-worktrees; pre-authorized)", fillcolor=lightblue, style=filled, shape=box];
   { rank=same; readiness; human_exit; }

   subgraph cluster_spec {
      label="superpowers:brainstorming in a subagent — supervisor adjudicates gates";
      delegate_brainstorming [label="Delegate subagent to run superpowers:brainstorming (produce spec)", shape=box];
      brainstorming_ask [label="Subagent stops: write handoff + send gate message", shape=box];
      supervisor_spec_triage_ready [label="Can adjudicate?", shape=diamond];
      supervisor_spec_triage [label="Adjudicate + upload Ruling", shape=box];
      brainstorming_resume [label="Delegate a new subagent to resume brainstorming", shape=box];
      brainstorming_done [label="Subagent ends: write report handoff + message", shape=box];

      delegate_brainstorming -> brainstorming_ask [label="question/approval"];
      delegate_brainstorming -> brainstorming_done [label="none"];
      brainstorming_ask -> supervisor_spec_triage_ready;
      supervisor_spec_triage_ready -> supervisor_spec_triage [label="yes"];
      supervisor_spec_triage -> brainstorming_resume;
      brainstorming_resume -> brainstorming_ask [label="0...N rounds", constraint=false];
      brainstorming_resume -> brainstorming_done;
   }

   subgraph cluster_plan {
      label="superpowers:writing-plans in a subagent — supervisor adjudicates gates";
      delegate_plan [label="Delegate subagent to run superpowers:writing-plans (produce plan)", shape=box];
      plan_ask [label="Subagent stops: write handoff + send gate message", shape=box];
      supervisor_plan_triage_ready [label="Can adjudicate?", shape=diamond];
      supervisor_plan_triage [label="Adjudicate + upload Ruling", shape=box];
      plan_resume [label="Delegate a new subagent to resume writing-plans", shape=box];
      plan_done [label="Subagent ends: write report handoff + message", shape=box];

      delegate_plan -> plan_ask [label="question/approval"];
      delegate_plan -> plan_done [label="none"];
      plan_ask -> supervisor_plan_triage_ready;
      supervisor_plan_triage_ready -> supervisor_plan_triage [label="yes"];
      supervisor_plan_triage -> plan_resume;
      plan_resume -> plan_ask [label="0...N rounds", constraint=false];
      plan_resume -> plan_done;
   }

   supervisor_spec_triage_ready -> human_exit [label="no: material gap", constraint=false];
   supervisor_plan_triage_ready -> human_exit [label="no: material gap", constraint=false];
   human_exit -> brainstorming_resume [label="spec gap: resume after answer", constraint=false];
   human_exit -> plan_resume [label="plan gap: resume after answer", constraint=false];
   human_exit -> readiness [label="re-evaluate after filling", constraint=false];

   "Issue text or link" -> readiness;
   readiness -> worktree [label="yes"];
   worktree -> delegate_brainstorming;
   readiness -> human_exit [label="no"];

   brainstorming_checkpoint [label="checkpoint 1: summarize spec + upload to Issue", fillcolor=lightblue, style=filled, shape="box"];
   brainstorming_done -> brainstorming_checkpoint -> delegate_plan;

   plan_checkpoint [label="checkpoint 2: summarize plan + upload to Issue", fillcolor=lightblue, style=filled, shape="box"];
   sdd [label="supervisor runs superpowers:subagent-driven-development in the worktree (finishing creates the PR)", fillcolor=lightgreen, style=filled, shape="box"];
   human_help [label="Human answers (SDD / finishing interactions)", fillcolor=lightyellow, style=filled, shape="box"];

   whole_checkpoint [label="checkpoint 3: summarize delivery + final review + upload to PR", fillcolor=lightblue, style=filled, shape="box"];
   human [label="Human PR review", fillcolor=lightyellow, style=filled, shape="box"];

   plan_done -> plan_checkpoint -> sdd;
   sdd -> human_help [label="interaction"];
   human_help -> sdd [label="continue after answer", constraint=false];
   sdd -> whole_checkpoint [label="done"];
   whole_checkpoint -> human;
}
```

> The graph shows the main flow/branches only; criteria, the `handoff.md`/message protocol, and checkpoint details are below and in the guide. Human answers are handled by trigger point: spec/plan forward to a Resume child, SDD continues directly, readiness fills the Issue, finishing continues.

### Checkpoints

Three checkpoints: after brainstorming, after the plan, and after execution creates the PR. Checkpoint 3's Delivery Summary includes the SDD final review; an optional collapsed `<details>` appendix may carry redacted original reports. Prompt templates, upload targets, and failure handling: [checkpoint sync guide](./references/checkpoint-sync.md).

### Gate handling

Interaction gates fall into two kinds: **approval requests (approved / denied)** and **non-approval questions (choices, open questions, and so on)**; a third kind, the menu row 4 preselects, is handled by the supervisor as controller. The supervisor adjudicates rows 1-3 itself: pre-authorization is not unconditional approval — every decision must pass the matching criteria; when the criteria cannot decide, ask the human (see below), and no menu is shown. SDD body interactions are excluded; the finishing call at the end is not part of them and follows row 4.

In this pipeline the supervisor acts as these native skills' human partner; the handling in rows 1–4 below explicitly overrides the native skills' corresponding instructions to confirm with the human, present a menu, or wait for an answer.

| # | Scenario | Handling |
|---|----------|----------|
| 1 | `superpowers:brainstorming`'s HARD-GATE approval request: the subagent asks for approval after writing the Spec (design doc). | The subagent writes `handoff.md` and ends its turn; the supervisor answers under the **approval criteria** below; after the answer, resume via the delegation guide's Resume. It must not invoke writing-plans before approval — nor after: once the Spec is Approved, the subagent writes a `kind: report` handoff and ends, and the supervisor dispatches writing-plans after checkpoint 1. |
| 2 | `superpowers:writing-plans`'s Execution Handoff approval request: the execution method is fixed at dispatch, and the subagent asks the plan to be confirmed as covering the request (the reply is Approved / Denied). | The subagent writes `handoff.md` and ends its turn; the supervisor answers under the **approval criteria** below; after the answer, resume via the delegation guide's Resume. It must not invoke SDD before approval — nor after: the subagent writes a `kind: report` handoff and ends, and the supervisor starts execution. |
| 3 | Any non-approval question raised during `superpowers:brainstorming` or `superpowers:writing-plans`. | Answer under the **general criteria** below. |
| 4 | `superpowers:finishing-a-development-branch` (invoked by the supervisor in the SDD context) asks about branch/PR choices. | Choose the push + create-PR option directly, without presenting the menu: `Push and create a Pull Request` for a named branch, `Push as new branch and create a Pull Request` for a detached HEAD. Derive the base branch from the plan / Issue / upstream / the target repository's contribution docs (`AGENTS.md`, `CONTRIBUTING.md`, PR template); if it still cannot be determined, ask the human for the base branch, then continue push + create-PR; do not substitute the repository default. If the target repository's contribution rules require human review before submission or a human-written PR summary, go to **Material gap handoff** and ask the human first; do not create the PR automatically. Record it in the whole checkpoint summary's Decisions section. |

**During pipeline delegation, rows 1-3 are subagent interaction gates**: the supervisor adjudicates them under the criteria; when the criteria cannot decide, it asks the human and forwards the answer (see below). **Row 4 is not a subagent interaction gate but a supervisor gate**: finishing is called by the supervisor as controller in the SDD context, and it preselects the option itself; no menu arises.

**SDD body interactions (excluding row 4) are not adjudicated here.** SDD avoids blocking where it can; if it still produces an interaction, the supervisor does not adjudicate or preselect — it presents the question to the human; after the human answers, SDD continues.

When the supervisor adjudicates or asks the human, the information sources are **only** the Issue, the codebase, the spec / plan already produced, checkpoint summaries and Rulings recorded in comments with `stage: triage` in their YAML frontmatter, and the subagent's reply (including the `handoff.md` path) — not the supervisor's personal preference.

#### Approval criteria (table rows 1-2)

This is not unconditional approval. **Row 1 (Spec approval)**: Spec complete + materially complete. **Row 2 (Plan approval)**: Plan complete + materially complete (the plan must align with the approved Spec).

- **Spec complete**: maps line-by-line to the Issue's target, intent, acceptance, constraints, and scope.
- **Plan complete**: covers all Spec / Issue requirements; the execution method is fixed as SDD.
- **Materially complete**: no material gap — nothing needs human information to judge correctly.

Upload every approval or denial as `Ruling: <Approved/Denied ...> — <why>` (`scripts/upload_messages --event triage --issue <issue-url> "Ruling: ... — ..."`). If Denied: a fixable gap goes back with a concrete revision list, dispatched via the delegation guide's Resume, and the supervisor adjudicates again; a material gap that needs human input goes to **Material gap handoff**: ask the human, then forward the answer and resume. Do not approve just to keep the pipeline moving.

#### General criteria (table row 3)

Before each adjudication, ask yourself; if every answer is yes, declare the decision as `Ruling: <what you decided> — <why>` and upload it (same `scripts/upload_messages` command as Approval criteria). If any answer is no: do not guess; go to **Material gap handoff**: ask the human, then forward the answer and resume.

- Is the information basis for the ruling sufficient?
- Would a senior professional in the domain make the same ruling?

#### Material gap handoff

When the readiness gate fails, a `kind: material` handoff arrives, the approval criteria find a material gap (Denied and needing human input), or a general criterion answers no:

1. Pause the pipeline: if it has not started (readiness), do not start; during a stage, keep the current child stopped and do not resume it.
2. The supervisor does not guess; ask the human a focused question (one at a time; include known options and a recommendation where useful, but do not push decisions the supervisor can make onto the human). Base the question on the Issue, the gap list, and the spec / plan / latest `handoff.md` already produced (the latter three if they exist).
3. After the human answers, upload it as `Ruling: <what you decided> — <why>` to the Issue (`scripts/upload_messages --event triage --issue <issue-url> "..."`), as the basis for later adjudication and compaction recovery.
4. Forward the answer and continue by trigger point:
   - **Readiness gate:** use the human answer to fill the Issue, then re-evaluate whether to start the pipeline.
   - **brainstorming / writing-plans stage:** dispatch a new child via the delegation guide's Resume; `gate_answered` is that gate's handoff, `answer` is the human answer; the old child stays stopped.
   - **SDD body interaction:** SDD runs in the supervisor's context; use the human answer directly as input and continue SDD.
   - **finishing (base branch cannot be determined):** after the base branch is supplied, return to finishing and continue push + create-PR.
5. If the human answer leaves a material gap, repeat 2-4. If the human explicitly asks for it, or the answer is insufficient and design exploration is needed, the supervisor runs `superpowers:brainstorming` in its own context by name (not delegated).

## After compaction

On recovery, trust local files; Issue/PR comments are only for sync/audit. Read as needed:

- **Latest handoff**: `<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/recv-gates/<N>/handoff.md`. Within a session, the largest `N` is the latest interaction; if the session id is lost, use the newest directory under `sessions/` and confirm the current Issue via `## Issue`. The handoff contains `stage` / `kind`, `## Decisions` / `## Constraints`, and `artifacts.spec` / `artifacts.plan`.
- **Worktree**: spec, plan, and SDD live there; recover it from `artifacts.spec` / `artifacts.plan` or `git worktree list` on the pipeline branch, and re-enter before acting. `.leap-aide` stays in `<repo>`.
- **Original spec / plan**: paths are in the handoff's `artifacts`; without a handoff, usually `<worktree>/docs/superpowers/specs/` and `<worktree>/docs/superpowers/plans/`. The original files win; `## Current Spec` / `## Current Plan` are only summaries.
- **SDD progress**: `progress.md` is usually in `<worktree>/.superpowers/sdd/<plan-file-name>/`; if the PR exists, use `git log` / the PR.

## Hard rules

1. **Do not bypass the upload entry point**: posting summaries/Rulings with `gh ... comment` directly loses the `stage` marker; always use `scripts/upload_messages`.
2. **Issue/PR comments hold only summaries or Rulings**: do not paste the full spec/plan, other subagent reports, raw dialogue/execution logs (including `live_transcript`), diffs, or test logs. The final review is summarized in the visible Delivery Summary; its reviewer report and scoped re-review may appear only in the optional collapsed `<details>` appendix, after redacting local absolute paths, session/delegation identifiers, and secrets.
3. **The SDD ledger is read-only to the auto-fix layer**: `progress.md` is maintained by SDD; this pipeline only reads it, never writes it. When acting as the SDD controller, follow SDD's own ledger rules.
4. **The pipeline runs in the worktree**: spec, plan, and SDD execute only in the worktree from the mandatory step; the main checkout's working tree is never modified. Do not work in place without an explicit human Ruling.
5. **Retain the worktree and SDD workspace**: never delete the worktree or `.superpowers/sdd/<plan>/`; they hold the audit log. Only a human may remove them.
6. **End the turn after a background dispatch**: do not poll or read `live_transcript`; the gate/report arrives as a new turn.

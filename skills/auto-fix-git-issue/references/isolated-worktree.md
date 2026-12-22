---
title: Isolated worktree
---

<div align="center">

**English** | [中文](isolated-worktree.zh-CN.md)

</div>

# Isolated worktree

Part of the `auto-fix-git-issue` skill.

Every pipeline runs in its own linked worktree. Create it after the readiness gate passes and before dispatching `superpowers:brainstorming`; spec, plan, and `superpowers:subagent-driven-development` (SDD) all execute there. The main checkout's working tree is never modified by the pipeline; it only holds `.leap-aide` runtime state.

## Rule

- The supervisor creates the worktree itself with `superpowers:using-git-worktrees`; do not delegate this step.
- This skill pre-authorizes creation; `using-git-worktrees` must treat that as a declared preference and not ask for consent.
- One worktree per pipeline (one Issue). Never reuse another pipeline's worktree.
- The main checkout stays on its original branch. Never run spec, plan, implementation, tests, or commits there.
- Read this guide before creating the worktree. `using-git-worktrees` owns the mechanics; this guide owns the pipeline contract.

## Create

1. Derive the pipeline branch name from the Issue and the target repository's contribution docs (`AGENTS.md`, `CONTRIBUTING.md`, PR template, existing branches). Follow the repository's own convention; if there is none, use a concise descriptive name. The name must not already exist locally or on the remote.
2. If the name cannot be derived, or it already exists, ask the human; do not silently reuse or rename.
3. Before creation, make sure `.worktrees/` is ignored without changing tracked files: `git check-ignore -q .worktrees || printf '.worktrees\n' >> "$(git rev-parse --git-common-dir)/info/exclude"`. If the repository already ignores it, do nothing.
4. Invoke `superpowers:using-git-worktrees` and create the worktree on that branch. It owns placement (`.worktrees/<branch>` by default), branch creation, and baseline setup.
5. Record the worktree's absolute path in the SDD ledger when SDD starts. Later handoffs' `artifacts.spec` / `artifacts.plan` also point inside it.

## Working directories by stage

- `repo` in every dispatch context stays the main checkout. Handoffs stay at `<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/...` and survive worktree removal.
- `workspace` in every dispatch context is the worktree, never the main checkout.
- `spec_out` and `plan_out` are under `<worktree>/docs/superpowers/specs/` and `<worktree>/docs/superpowers/plans/`.
- Run SDD scripts from the worktree (`bash <skill-dir>/scripts/sdd-workspace -C <worktree> <plan>` or after `cd`). The SDD ledger, briefs, reports, and review packages live under `<worktree>/.superpowers/sdd/`.
- Pitfall: `sdd-workspace`, `task-brief`, and `review-package` resolve their OUTPUT directory from the current cwd. On hosts where terminal cwd persists between calls (e.g. Hermes), a stale cwd (such as after `cd` into the skill dir) silently writes briefs/packages outside the worktree — always pass `workdir=` or an explicit `cd`. On hosts where each command runs in a new shell session without `workdir=` (e.g. Antigravity `run_command`), cwd does not persist across calls — always prefix every command with `cd <worktree> && ...` or pass `-C <worktree>`. In both cases, verify the printed output path is under `<worktree>/.superpowers/sdd/`.
- Finishing runs in the worktree; its push + create-PR choice keeps the worktree by design.

## Verify and recover

Before dispatching a stage, and after compaction, prove the session is in the worktree:

```bash
pwd -P
git rev-parse --show-toplevel
git rev-parse --git-dir
git rev-parse --git-common-dir
git branch --show-current
```

`GIT_DIR != GIT_COMMON` distinguishes a linked worktree from the main checkout; `--show-toplevel` must equal the recorded worktree path and the branch must be the pipeline branch. If the session is in the main checkout, re-enter the worktree before acting. If the worktree is missing, stop and ask the human.

After compaction, recover the worktree path with `git -C <dir> rev-parse --show-toplevel` using a directory from the latest handoff's `artifacts.spec` / `artifacts.plan`, or from `git worktree list` filtered by the pipeline branch. `.leap-aide` remains in the main checkout.

## Failure and override

`using-git-worktrees` falls back to working in place when `git worktree add` is denied by a sandbox. This pipeline overrides that fallback: do not continue in the main checkout. Stop and ask the human and report the exact error and the intended worktree path.

If the human explicitly authorizes in-place work, record it as a Ruling (`Ruling: ... — ...`) and upload it to the Issue before continuing. Until then, no brainstorming, plan, or SDD dispatch starts.

## Delivery and retention

The pipeline always selects push + create-PR at finishing. `finishing-a-development-branch` keeps the worktree for PR feedback, so the worktree remains after delivery; this is expected, not a leak.

SDD's final-review step normally deletes its plan workspace with `rm -rf <workspace>`. This pipeline overrides that: `<worktree>/.superpowers/sdd/<plan>/` holds the detailed local audit records (ledger, briefs, reports, review packages) and must be kept. Never delete it automatically, and do not run `git clean -fdx`; the same applies to the worktree.
